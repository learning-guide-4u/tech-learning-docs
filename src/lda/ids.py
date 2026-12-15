"""Unique IDs for runs and records."""

from __future__ import annotations

import re
import secrets
from datetime import UTC, date, datetime

from lda import clock
from lda.errors import LdaError

RUN_ID = re.compile(r"run_([0-9]{8}T[0-9]{6}Z)_[0-9a-f]{16}")
RUN_TIME_FORMAT = "%Y%m%dT%H%M%SZ"
KIND = re.compile(r"[a-z]+")


class InvalidIdError(LdaError):
    code = "invalid_id"


def new_run_id() -> str:
    """For example run_20261215T101530Z_9f2c4e7ab1d05836: when it started, then a random part."""
    return f"run_{clock.now().strftime(RUN_TIME_FORMAT)}_{secrets.token_hex(8)}"


def run_date(run_id: str) -> date:
    """The UTC day a run started, which is also the name of the folder that holds its file.

    A run ID can be typed by a user and becomes part of a file path. Accepting only our exact
    format means something like "../../secrets" can never reach the disk.
    """
    match = RUN_ID.fullmatch(run_id)
    if match:
        try:
            return datetime.strptime(match[1], RUN_TIME_FORMAT).replace(tzinfo=UTC).date()
        except ValueError:
            pass  # The right shape but not a real date, such as month 13.
    raise InvalidIdError(
        "That is not a run ID.",
        hint="A run ID looks like run_20261215T101530Z_9f2c4e7ab1d05836.",
    )


def new_record_id(kind: str) -> str:
    """For example note_3f9a...: the kind in front makes an ID easy to recognise in a log."""
    if not KIND.fullmatch(kind):
        raise ValueError("The kind of record must be lowercase letters, such as 'note'.")
    return f"{kind}_{secrets.token_hex(16)}"
