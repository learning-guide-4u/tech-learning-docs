"""A time on a clock in a particular place.

"9 am in London" must stay 9 am when the clocks change, so we store what the clock shows and
the name of the time zone, and work out the exact moment when it is needed.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, field_validator

from lda import clock
from lda.errors import LdaError


class NoSuchTimeError(LdaError):
    code = "no_such_time"


class LocalTime(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    local: datetime  # What the clock on the wall shows
    zone: str  # For example "Asia/Kolkata"
    # When the clocks go back, one hour happens twice: 0 is the first time, 1 the second.
    fold: Literal[0, 1] = 0

    @field_validator("local")
    @classmethod
    def _has_no_offset(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            raise ValueError("give the local time without an offset, and the zone separately")
        return value

    @field_validator("zone")
    @classmethod
    def _is_known(cls, value: str) -> str:
        if value not in clock.time_zones():
            raise ValueError("this is not a known time zone, such as Asia/Kolkata")
        return value

    @classmethod
    def at(cls, local: datetime, zone: str, *, fold: Literal[0, 1] = 0) -> Self:
        """Use this for a new time. It also checks that the time really exists.

        When the clocks go forward, one hour is skipped. Python accepts such a time without
        a word and means something else by it.

        Opening a saved record does not make this check. Governments change time zone rules,
        and an event saved under the old rules must still open.
        """
        result = cls(local=local, zone=zone, fold=fold)
        if result.moment.astimezone(ZoneInfo(zone)).replace(tzinfo=None) != local:
            raise NoSuchTimeError(
                f"{local:%H:%M} on {local:%d %B %Y} does not exist in {zone}.",
                hint="The clocks go forward and skip that hour. Choose a time before or after it.",
            )
        return result

    @property
    def moment(self) -> datetime:
        """The exact moment, in UTC. Use it to compare times in different places."""
        return self.local.replace(tzinfo=ZoneInfo(self.zone), fold=self.fold).astimezone(UTC)
