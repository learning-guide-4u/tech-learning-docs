"""Set-up shared by every test. pytest loads this file by itself."""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import safety_net

from lda import clock, logs, observability, redaction
from lda.observability import recorder

safety_net.install()


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Give each test its own empty home folder and no LDA settings from this computer."""
    for name in list(os.environ):
        if name.upper().startswith("LDA_"):
            monkeypatch.delenv(name)

    user_folder = tmp_path / "user"
    home = user_folder / "lda"
    home.mkdir(parents=True)
    for name in ("LOCALAPPDATA", "APPDATA", "USERPROFILE", "HOME"):
        monkeypatch.setenv(name, str(user_folder))
    monkeypatch.setenv("LDA_HOME", str(home))
    return home


@pytest.fixture(autouse=True)
def nothing_blocked() -> Iterator[None]:
    """Fail the test if something was blocked, even if the code hid the error."""
    safety_net.blocked.clear()
    yield
    actions = list(safety_net.blocked)
    safety_net.blocked.clear()
    assert not actions, f"This test tried to: {actions}"


@pytest.fixture(autouse=True)
def no_known_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forget any secret that an earlier test registered."""
    monkeypatch.setattr(redaction, "_shared", redaction.Redactor())


@pytest.fixture(autouse=True)
def fresh_logs_and_records(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Report our own recording mistakes as errors, and close every file after the test."""
    monkeypatch.setattr(recorder, "STRICT", True)
    yield
    observability.configure(None)
    logs.stop_logging()


class PretendClock:
    """Stands still until a test moves it."""

    def __init__(self) -> None:
        self.moment = datetime(2026, 3, 16, 9, 0, tzinfo=UTC)
        self.seconds = 1000.0

    def move(self, **amount: float) -> None:
        """For example move(minutes=5)."""
        step = timedelta(**amount)
        self.moment += step
        self.seconds += step.total_seconds()


@pytest.fixture
def pretend_clock(monkeypatch: pytest.MonkeyPatch) -> PretendClock:
    """Replace the real clock. March 2026 matches the dates in the seed data."""
    pretend = PretendClock()
    monkeypatch.setattr(clock, "now", lambda: pretend.moment)
    monkeypatch.setattr(clock, "monotonic", lambda: pretend.seconds)
    return pretend
