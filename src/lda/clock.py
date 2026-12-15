"""The only place in the project that reads the time.

Code calls clock.now() and clock.monotonic() instead of asking Python directly. Tests can
then swap these for a pretend clock and check things like "what happens at midnight".
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from functools import cache
from zoneinfo import available_timezones


def now() -> datetime:
    """The current moment, always in UTC. Use it to record when something happened."""
    return datetime.now(UTC)


def monotonic() -> float:
    """Seconds on a stopwatch that only goes forward. Use it to measure how long something took.

    Subtracting two now() values can be wrong, even negative, if Windows corrects its clock
    in between.
    """
    return time.perf_counter()


def to_text(moment: datetime) -> str:
    """Write a moment in our one standard form, for example 2026-12-15T10:15:30.123Z."""
    if moment.tzinfo is None:
        raise ValueError("This time has no time zone, so it does not name an exact moment.")
    text = moment.astimezone(UTC).isoformat(timespec="milliseconds")
    return text.replace("+00:00", "Z")


@cache
def time_zones() -> frozenset[str]:
    """Every time zone name we accept, such as Asia/Kolkata."""
    return frozenset(available_timezones())
