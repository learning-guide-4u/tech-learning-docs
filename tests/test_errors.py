from __future__ import annotations

import pytest

from lda.errors import LdaError


def test_error_explains_the_problem_and_the_fix() -> None:
    error = LdaError("The data folder is missing.", hint="Is the drive connected?")
    assert str(error) == "The data folder is missing."
    assert error.explain() == "The data folder is missing.\nIs the drive connected?"


def test_hint_is_optional() -> None:
    assert LdaError("Something is wrong.").explain() == "Something is wrong."


def test_one_except_catches_every_planned_error() -> None:
    class DriveError(LdaError):
        code = "drive_missing"

    with pytest.raises(LdaError) as caught:
        raise DriveError("No drive.")
    assert caught.value.code == "drive_missing"
