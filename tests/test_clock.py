from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from conftest import PretendClock

from lda import clock


def test_now_is_in_utc() -> None:
    assert clock.now().tzinfo is UTC


def test_stopwatch_never_goes_backwards() -> None:
    readings = [clock.monotonic() for _ in range(1000)]
    assert readings == sorted(readings)


def test_standard_text_form() -> None:
    assert clock.to_text(datetime(2026, 12, 15, 10, 15, 30, 123456, UTC)) == (
        "2026-12-15T10:15:30.123Z"
    )


def test_other_time_zones_are_converted() -> None:
    india = timezone(timedelta(hours=5, minutes=30))
    assert clock.to_text(datetime(2026, 12, 15, 1, 30, tzinfo=india)) == "2026-12-14T20:00:00.000Z"


def test_time_without_a_zone_is_refused() -> None:
    with pytest.raises(ValueError, match="no time zone"):
        clock.to_text(datetime(2026, 12, 15))


def test_tests_can_control_the_clock(pretend_clock: PretendClock) -> None:
    started = clock.monotonic()
    pretend_clock.move(minutes=5)
    assert clock.monotonic() - started == 300
    assert clock.to_text(clock.now()) == "2026-03-16T09:05:00.000Z"
