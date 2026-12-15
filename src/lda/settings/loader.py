"""Combines every source of settings, checks them and explains all mistakes at once."""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import SecretStr, ValidationError
from tzlocal import get_localzone_name

from lda.clock import time_zones
from lda.errors import LdaError
from lda.redaction import SHORTEST_SECRET, hide_secrets, register_secret
from lda.settings import sources
from lda.settings.model import SETTINGS, Settings
from lda.settings.secrets import Secrets, problem_with
from lda.settings.sources import Layer, Problem
from lda.text import to_one_line

CONFIG_FILE = "config.toml"
ENV_FILE = ".env"
FILE_LAYER = 1  # Where config.toml is in the list that read_layers returns


class SettingsError(LdaError):
    """One or more settings are wrong. explain() lists every problem."""

    code = "invalid_settings"

    def __init__(self, problems: Iterable[Problem]) -> None:
        self.problems = tuple(problems)
        count = len(self.problems)
        super().__init__(f"{count} problem{'s' if count > 1 else ''} in your settings.")

    def explain(self) -> str:
        parts = [self.message]
        for number, problem in enumerate(self.problems, start=1):
            lines = [f"{number}. {problem.what}", f"   Where: {problem.where}"]
            if problem.fix:
                lines.append(f"   Fix: {problem.fix}")
            # Names and paths come from the user, so make them safe to show.
            parts.append("\n".join(hide_secrets(to_one_line(line)) for line in lines))
        return "\n\n".join(parts)


@dataclass(frozen=True)
class LoadedSettings:
    home: Path
    settings: Settings
    secrets: Secrets
    where: Mapping[str, str]  # Where each setting or secret that is set came from


def load_settings(overrides: Iterable[str] = ()) -> LoadedSettings:
    """Read every source and combine them, or raise SettingsError."""
    home = sources.home_folder()
    return combine(home, read_layers(home, overrides))


def read_layers(home: Path, overrides: Iterable[str] = ()) -> list[Layer]:
    """Every source, lowest priority first."""
    return [
        default_layer(home),
        sources.read_config_file(home / CONFIG_FILE),  # Position FILE_LAYER
        sources.read_env_file(home / ENV_FILE),
        sources.read_environment(os.environ),
        sources.read_overrides(overrides),
    ]


def combine(home: Path, layers: list[Layer]) -> LoadedSettings:
    """Check every layer, then let the highest one win for each setting."""
    # Do this before anything can fail, so no error or log can show a key.
    for layer in layers:
        for secret in layer.secrets.values():
            if len(secret) >= SHORTEST_SECRET:
                register_secret(secret)

    defaults = layers[0].settings
    problems = [problem for layer in layers for problem in check(layer, defaults)]
    if problems:
        raise SettingsError(problems)

    values: dict[str, Any] = {}
    secrets: dict[str, str] = {}
    where = dict.fromkeys(SETTINGS, "default")
    for layer in layers:  # A later layer replaces values from an earlier one
        values |= layer.settings
        secrets |= layer.secrets
        where |= dict.fromkeys([*layer.settings, *layer.secrets], layer.where)

    return LoadedSettings(
        home=home,
        settings=Settings.model_validate(nest(values)),
        secrets=Secrets({name: SecretStr(value) for name, value in secrets.items()}),
        where=where,
    )


def default_layer(home: Path) -> Layer:
    """The two defaults that depend on this computer. The others are in model.py."""
    return Layer(
        "default", settings={"storage.data_dir": home / "data", "user.timezone": detect_time_zone()}
    )


def detect_time_zone() -> str:
    try:
        name = get_localzone_name()
    except Exception:  # The library documents no fixed list of errors for odd computers.
        name = None
    return name if name in time_zones() else "UTC"


def check(layer: Layer, defaults: Mapping[str, Any]) -> list[Problem]:
    """All problems in one source, including values that a higher source would replace.

    Checking each source on top of the defaults means any error must belong to that source.
    """
    problems = list(layer.problems)
    try:
        Settings.model_validate(nest({**defaults, **layer.settings}))
    except ValidationError as error:
        # Use only the location and our own hint. The rest of the error contains the value.
        for detail in error.errors():
            name = ".".join(str(part) for part in detail["loc"][:2])
            hint = str(detail.get("ctx", {}).get("error", "")) or None
            problems.append(
                Problem(f'"{name}" must be {SETTINGS[name].must_be}.', layer.where, hint)
            )
    for name, secret in layer.secrets.items():
        wrong = problem_with(name, secret)
        if wrong:
            problems.append(Problem(f"{name} {wrong}.", layer.where))
    return problems


def nest(values: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Turn {"logging.level": "INFO"} into {"logging": {"level": "INFO"}}."""
    nested: dict[str, dict[str, Any]] = {}
    for name, value in values.items():
        group, field = name.split(".")
        nested.setdefault(group, {})[field] = value
    return nested
