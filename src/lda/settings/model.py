"""Every ordinary setting, in one place.

To add a setting, add one line to a group below. Its name, checks, error message and
documentation all come from that line. Secrets are not here; see secrets.py.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from lda.clock import time_zones
from lda.text import closest

# "live" settings can change while the app runs. "restart" settings wait for the next start.
# A setting may be live only if all three are true:
#   1. the code reads it each time it is used, not once at startup
#   2. changing it cannot strand data or break something that is already open
#   3. it is not a secret and does not control who can reach the app
Applies = Literal["live", "restart"]


def setting(default: Any = ..., *, about: str, must_be: str, applies: Applies, **rules: Any) -> Any:
    """Declare a setting. "must_be" completes the sentence: "logging.level must be ..."."""
    extra: dict[str, Any] = {"must_be": must_be, "applies": applies}
    return Field(default, description=about, json_schema_extra=extra, **rules)


# --- Checks for particular kinds of value -------------------------------------------------
#
# A check returns the value to use, or raises ValueError. The text of the ValueError is an
# extra hint for the user, so it must never repeat the value: it could be a misplaced secret.


def choose(value: object, options: Iterable[str]) -> str:
    """Accept one of the options, ignoring capital letters."""
    if isinstance(value, str):
        for option in options:
            if option.casefold() == value.strip().casefold():
                return option
        suggestion = closest(value, options)
        if suggestion:
            raise ValueError(f'Did you mean "{suggestion}"?')
    raise ValueError


def one_of(*options: str) -> Callable[[object], str]:
    return lambda value: choose(value, options)


def check_time_zone(value: object) -> str:
    return choose(value, time_zones())


def check_not_true_or_false(value: object) -> object:
    # Python counts true as 1, so "retention_days = true" would quietly become one day.
    if isinstance(value, bool):
        raise ValueError
    return value


def check_time_of_day(value: object) -> time:
    if isinstance(value, time) and value.tzinfo is None:  # TOML can hold a time directly
        return value
    if isinstance(value, str):
        match = re.fullmatch(r"([01][0-9]|2[0-3]):([0-5][0-9])", value.strip())
        if match:
            return time(int(match[1]), int(match[2]))
    raise ValueError


def check_folder(value: object) -> Path:
    if isinstance(value, Path):
        value = str(value)
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    if re.search(r"[\x00-\x1f]", value):
        # "D:\new" in double quotes is read as D:, a new line, then "ew".
        raise ValueError(
            r"In double quotes, \n and \t have a special meaning. "
            r"Use single quotes instead, for example 'D:\new'."
        )
    path = os.path.expandvars(os.path.expanduser(value.strip()))
    if re.search(r"%[^%\\/]+%", path):
        raise ValueError("It uses a %NAME% that does not exist on this computer.")
    # Path.is_absolute, because os.path.isabs accepts "\data" without a drive letter.
    if not Path(path).is_absolute():
        raise ValueError(r"Start from the drive, for example 'D:\lda-data'.")
    if os.name == "nt" and re.search(r'[<>"|?*]', path):
        raise ValueError('Windows does not allow < > " | ? or * in a folder name.')
    return Path(os.path.normpath(path))


WholeNumber = Annotated[int, BeforeValidator(check_not_true_or_false)]
TimeOfDay = Annotated[time, BeforeValidator(check_time_of_day)]


# --- The settings -------------------------------------------------------------------------


class Group(BaseModel):
    # forbid: an unknown name is an error.  frozen: nobody can change a setting by accident.
    model_config = ConfigDict(extra="forbid", frozen=True)


class Storage(Group):
    # No default here because it depends on the home folder. The loader supplies it.
    data_dir: Annotated[Path, BeforeValidator(check_folder)] = setting(
        about="Folder that holds all of your data",
        must_be="a full folder path",
        applies="restart",
    )


class Logging(Group):
    level: Annotated[str, BeforeValidator(one_of("DEBUG", "INFO", "WARNING", "ERROR"))] = setting(
        "INFO",
        about="How much detail to write to the log",
        must_be="DEBUG, INFO, WARNING or ERROR",
        applies="live",
    )
    console_format: Annotated[str, BeforeValidator(one_of("human", "json"))] = setting(
        "human",
        about="How log lines look on screen",
        must_be="human or json",
        applies="restart",
    )
    retention_days: WholeNumber = setting(
        30,
        about="How many days to keep logs",
        must_be="a whole number from 1 to 3650",
        applies="live",
        ge=1,
        le=3650,
    )


class Observability(Group):
    retention_days: WholeNumber = setting(
        90,
        about="How many days to keep the records of past runs",
        must_be="a whole number from 1 to 3650",
        applies="live",
        ge=1,
        le=3650,
    )


class User(Group):
    # No default here because it is detected from Windows. The loader supplies it.
    timezone: Annotated[str, BeforeValidator(check_time_zone)] = setting(
        about="Your time zone",
        must_be="a time zone name such as Asia/Kolkata or Europe/London",
        applies="live",
    )
    locale: str = setting(
        "en-IN",
        about="Your language and region",
        must_be="a language and region such as en-IN or en-GB",
        applies="live",
        pattern=r"^[a-z]{2,3}-[A-Z]{2}\z",
    )
    work_start: TimeOfDay = setting(
        time(9, 0),
        about="When your working day starts",
        must_be='a time from "00:00" to "23:59", in quotes',
        applies="live",
    )
    work_end: TimeOfDay = setting(
        time(18, 0),
        about="When your working day ends. Earlier than the start means after midnight",
        must_be='a time from "00:00" to "23:59", in quotes',
        applies="live",
    )


# The next three groups come from the seed data file settings-profiles.json. M1 stores and
# checks them; M4 (reminders) and M5 (assistants) act on them.


class Assistant(Group):
    tone: Annotated[
        str, BeforeValidator(one_of("neutral", "friendly", "friendly-professional"))
    ] = setting(
        "neutral",
        about="How the assistant sounds",
        must_be="neutral, friendly or friendly-professional",
        applies="live",
    )
    verbosity: Annotated[str, BeforeValidator(one_of("minimal", "normal", "detailed"))] = setting(
        "normal",
        about="How long answers are",
        must_be="minimal, normal or detailed",
        applies="live",
    )
    formality: Annotated[str, BeforeValidator(one_of("low", "medium", "high"))] = setting(
        "medium",
        about="How formal answers are",
        must_be="low, medium or high",
        applies="live",
    )
    persona: Annotated[
        str, BeforeValidator(one_of("executive-assistant", "terse-analyst", "tutor"))
    ] = setting(
        "executive-assistant",
        about="The role the assistant plays",
        must_be="executive-assistant, terse-analyst or tutor",
        applies="live",
    )
    model_preference: Annotated[str, BeforeValidator(one_of("fast", "balanced", "strong"))] = (
        setting(
            "balanced",
            about="What matters most when choosing a model",
            must_be="fast, balanced or strong",
            applies="live",
        )
    )


class Notifications(Group):
    reminders: Annotated[
        str, BeforeValidator(one_of("all", "urgent_only", "personal_only", "off"))
    ] = setting(
        "all",
        about="Which reminders to show",
        must_be="all, urgent_only, personal_only or off",
        applies="live",
    )
    digest: Annotated[str, BeforeValidator(one_of("off", "daily", "weekly"))] = setting(
        "daily",
        about="How often to send a summary",
        must_be="off, daily or weekly",
        applies="live",
    )


class QuietHours(Group):
    enabled: bool = setting(
        False,
        about="Whether to stay quiet during the hours below",
        must_be="true or false",
        applies="live",
    )
    start: TimeOfDay = setting(
        time(22, 0),
        about="When quiet hours start",
        must_be='a time from "00:00" to "23:59", in quotes',
        applies="live",
    )
    end: TimeOfDay = setting(
        time(8, 0),
        about="When quiet hours end. Earlier than the start means the next morning",
        must_be='a time from "00:00" to "23:59", in quotes',
        applies="live",
    )


class Limits(Group):
    max_message_chars: WholeNumber = setting(
        100_000,
        about="Longest message the assistant accepts, in characters",
        must_be="a whole number from 1000 to 10000000",
        applies="live",
        ge=1_000,
        le=10_000_000,
    )


class Settings(Group):
    storage: Storage
    logging: Logging = Logging()
    observability: Observability = Observability()
    user: User
    assistant: Assistant = Assistant()
    notifications: Notifications = Notifications()
    quiet_hours: QuietHours = QuietHours()
    limits: Limits = Limits()


# --- Looking up facts about a setting -----------------------------------------------------


@dataclass(frozen=True)
class SettingInfo:
    name: str  # For example "logging.level"
    about: str
    must_be: str
    applies: Applies


def _describe() -> dict[str, SettingInfo]:
    found = {}
    for group_name, group in Settings.model_fields.items():
        assert group.annotation is not None
        for field_name, field in group.annotation.model_fields.items():
            extra = field.json_schema_extra
            assert isinstance(extra, dict)
            name = f"{group_name}.{field_name}"
            found[name] = SettingInfo(
                name=name,
                about=field.description or "",
                must_be=str(extra["must_be"]),
                applies="live" if extra["applies"] == "live" else "restart",
            )
    return found


SETTINGS: dict[str, SettingInfo] = _describe()
GROUPS = frozenset(Settings.model_fields)


def value_of(settings: Settings, name: str) -> Any:
    group, field = name.split(".")
    return getattr(getattr(settings, group), field)
