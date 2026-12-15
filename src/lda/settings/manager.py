"""Holds the settings in use now, and applies changes while the app is running.

A background thread looks at config.toml once a second, so it does not matter whether the
change came from "lda config set", a text editor or the user's own tool.

The rules:
  - A change is applied only after the file has stayed the same for two looks in a row, so a
    half-written file is never used.
  - The whole file is checked first. If anything is wrong, nothing changes.
  - "live" settings change together. "restart" settings keep their value until the next start.
  - .env and environment variables are read once, at startup.

Code that uses a live setting must ask for manager.current each time, not keep a copy.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from lda import observability
from lda.settings import sources
from lda.settings.loader import (
    CONFIG_FILE,
    FILE_LAYER,
    LoadedSettings,
    SettingsError,
    combine,
    nest,
    read_layers,
)
from lda.settings.model import SETTINGS, Settings, value_of

log = logging.getLogger(__name__)

SECONDS_BETWEEN_LOOKS = 1.0


@dataclass(frozen=True)
class Change:
    applied: tuple[str, ...]  # Names of the settings that have just changed
    waiting: tuple[str, ...]  # Names of the settings that will change after a restart


Subscriber = Callable[[LoadedSettings, Change], None]


class SettingsManager:
    def __init__(self, overrides: Iterable[str] = ()) -> None:
        """Load the settings, or raise SettingsError."""
        self.home = sources.home_folder()
        self._path = self.home / CONFIG_FILE
        # Remember the content before reading it, so a change in between is noticed later.
        self._used = self._last_seen = self._content()
        self._layers = read_layers(self.home, overrides)
        self.current: LoadedSettings = combine(self.home, self._layers)
        self.problem: SettingsError | None = None  # Why the latest change was refused
        self._waiting: tuple[str, ...] = ()
        self._subscribers: list[Subscriber] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def subscribe(self, subscriber: Subscriber) -> None:
        """Ask to be told after live settings change."""
        self._subscribers.append(subscriber)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._watch, name="settings", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join()

    def _watch(self) -> None:
        while not self._stop.wait(SECONDS_BETWEEN_LOOKS):
            try:
                self.look()
            except Exception:
                log.exception("Checking the settings file failed. It will be tried again.")

    def look(self) -> Change | None:
        """Look at the file once, and apply it if it has changed and settled."""
        try:
            content = self._content()
        except OSError:
            return None  # Another program is using it. Look again next time.
        settled = content == self._last_seen
        self._last_seen = content
        if content == self._used or not settled:
            return None
        self._used = content
        return self._apply()

    def _content(self) -> bytes | None:
        try:
            return self._path.read_bytes()
        except FileNotFoundError:
            return None

    def _apply(self) -> Change | None:
        with observability.run("settings", "settings.changed") as run:
            layers = list(self._layers)
            layers[FILE_LAYER] = sources.read_config_file(self._path)
            try:
                wanted = combine(self.home, layers)
            except SettingsError as error:
                self.problem = error
                run.record("settings.refused", status="error", error=error)
                log.error("config.toml has a mistake, so the earlier settings stay in use.")
                for problem in error.problems:
                    log.error("%s %s", problem.what, problem.fix or "")
                return None

            self.problem = None
            before = self.current
            self.current = keep_restart_settings(before, wanted)
            change = Change(
                applied=differences(before.settings, self.current.settings),
                waiting=differences(self.current.settings, wanted.settings),
            )
            newly_waiting = change.waiting != self._waiting
            self._waiting = change.waiting
            if not change.applied and not newly_waiting:
                return None  # For example, only a comment was edited

            run.record(
                "settings.applied", attrs={"settings": change.applied, "waiting": change.waiting}
            )
            if change.applied:
                log.info("Settings changed: %s", ", ".join(change.applied))
            if change.waiting:
                log.warning("Restart to apply: %s", ", ".join(change.waiting))
            for subscriber in self._subscribers:
                try:
                    subscriber(self.current, change)
                except Exception:
                    log.exception("Part of the app could not react to the new settings.")
            return change


def keep_restart_settings(now: LoadedSettings, wanted: LoadedSettings) -> LoadedSettings:
    """The wanted settings, except that "restart" settings keep the value they have now."""

    def source(name: str) -> LoadedSettings:
        return wanted if SETTINGS[name].applies == "live" else now

    return LoadedSettings(
        home=now.home,
        settings=Settings.model_validate(
            nest({name: value_of(source(name).settings, name) for name in SETTINGS})
        ),
        secrets=now.secrets,
        where={**now.where, **{name: source(name).where[name] for name in SETTINGS}},
    )


def differences(first: Settings, second: Settings) -> tuple[str, ...]:
    return tuple(name for name in SETTINGS if value_of(first, name) != value_of(second, name))
