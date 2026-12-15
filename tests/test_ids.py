from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from conftest import PretendClock

from lda.ids import InvalidIdError, new_record_id, new_run_id, run_date


def test_run_id_holds_its_date(pretend_clock: PretendClock) -> None:
    pretend_clock.moment = datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)
    run_id = new_run_id()
    assert run_id.startswith("run_20261231T235959Z_")
    pretend_clock.move(seconds=2)  # It is next year now, but the run keeps its own date.
    assert run_date(run_id) == date(2026, 12, 31)


def test_ids_made_at_the_same_moment_differ(pretend_clock: PretendClock) -> None:
    assert len({new_run_id() for _ in range(10_000)}) == 10_000


def test_run_ids_sort_by_time(pretend_clock: PretendClock) -> None:
    run_ids = []
    for _ in range(5):
        run_ids.append(new_run_id())
        pretend_clock.move(hours=7)
    assert run_ids == sorted(run_ids)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "hello",
        "../../secrets",
        "run_20261215T101530Z_9f2c4e7ab1d05836/../../x",
        "run_20261215T101530Z_9f2c4e7ab1d05836\n",
        "RUN_20261215T101530Z_9F2C4E7AB1D05836",
        "run_20261315T101530Z_9f2c4e7ab1d05836",  # Month 13
        "run_२०२६१२१५T101530Z_9f2c4e7ab1d05836",  # Hindi digits
    ],
)
def test_anything_else_is_refused(text: str) -> None:
    with pytest.raises(InvalidIdError) as caught:
        run_date(text)
    assert "looks like" in caught.value.explain()


def test_record_id_shows_its_kind() -> None:
    first, second = new_record_id("note"), new_record_id("note")
    assert first.startswith("note_")
    assert first != second


@pytest.mark.parametrize("kind", ["", "Note", "my note", "../note"])
def test_bad_kind_is_refused(kind: str) -> None:
    with pytest.raises(ValueError):
        new_record_id(kind)
