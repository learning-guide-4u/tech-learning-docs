"""Tasks, events, notes, conversations and messages, and opening old versions of them."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, ClassVar

import pytest
from conftest import PretendClock

from lda.domain import (
    Conversation,
    Event,
    LocalTime,
    Note,
    Record,
    RecordError,
    Task,
    new_message,
    open_record,
)
from lda.domain.models import RECORD_TYPES
from lda.domain.time import NoSuchTimeError

FIXTURES = Path(__file__).parent / "fixtures" / "records"


def saved(kind: str, version: int = 1) -> dict[str, Any]:
    content: dict[str, Any] = json.loads(
        (FIXTURES / f"v{version}" / f"{kind}.json").read_text(encoding="utf-8")
    )
    return content


def examples() -> list[Record]:
    conversation = Conversation.create(title="Planning the week")
    return [
        Task.create(title="Send invoice", due="2026-03-20"),
        Event.create(
            title="Dentist",
            starts=LocalTime.at(datetime(2026, 3, 17, 10), "Asia/Kolkata"),
            ends=LocalTime.at(datetime(2026, 3, 17, 11), "Asia/Kolkata"),
        ),
        Note.create(title="Ideas", body="नमस्ते 🙂\nsecond line"),
        conversation,
        new_message(conversation.id, "user", "What is on today?", max_chars=100),
    ]


# --- Saving and opening -------------------------------------------------------------------


@pytest.mark.parametrize("record", examples(), ids=lambda record: record.KIND)
def test_a_record_is_the_same_after_saving_and_opening(record: Record) -> None:
    text = json.dumps(record.to_dict())
    assert open_record(json.loads(text)) == record


@pytest.mark.parametrize(
    "path", sorted(FIXTURES.rglob("*.json")), ids=lambda p: f"{p.parent.name}-{p.stem}"
)
def test_every_record_ever_released_still_opens(path: Path) -> None:
    content = json.loads(path.read_text(encoding="utf-8"))
    record = open_record(content)
    assert path.stem == record.KIND and record.id == content["id"]


@pytest.mark.parametrize("record_type", RECORD_TYPES.values(), ids=RECORD_TYPES)
def test_changing_a_record_without_a_new_version_is_noticed(record_type: type[Record]) -> None:
    """If this fails: raise VERSION, add an upgrade and save a new example. See records.py."""
    example = saved(record_type.KIND, record_type.VERSION)
    assert open_record(example).to_dict() == example
    assert set(example) == {"kind", "schema_version", *record_type.model_fields}
    assert set(record_type.UPGRADES) == set(range(1, record_type.VERSION))


def test_a_note_from_the_first_release_opens_two_versions_later() -> None:
    class NoteV3(Record):
        KIND: ClassVar[str] = "note"
        VERSION: ClassVar[int] = 3
        UPGRADES: ClassVar = {
            1: lambda old: {**old, "tags": []},  # Version 2 added tags
            2: lambda old: {"text": old.pop("body"), **old},  # Version 3 renamed body
        }
        title: str
        text: str
        tags: list[str]

    first = saved("note")
    opened = open_record(first, {"note": NoteV3})
    assert isinstance(opened, NoteV3)
    assert (opened.text, opened.tags) == (first["body"], [])
    assert opened.to_dict()["schema_version"] == 3
    assert first == saved("note")  # The caller's copy has not changed

    second = {**first, "schema_version": 2, "tags": ["home"]}
    assert open_record(second, {"note": NoteV3}).to_dict()["tags"] == ["home"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"schema_version": 2}, "newer version"),
        ({"schema_version": None}, "which version"),
        ({"schema_version": "1"}, "which version"),
        ({"schema_version": 0}, "which version"),
        ({"kind": "Dentist"}, "unknown kind"),
        ({"kind": ["note"]}, "unknown kind"),
        ({"title": 5}, "title:"),
        ({"Dentist": "x"}, "not valid"),
        ({"created_at": "2026-03-16T09:00:00"}, "created_at:"),
    ],
)
def test_a_record_we_cannot_open_is_explained(change: dict[str, Any], message: str) -> None:
    with pytest.raises(RecordError, match=message):
        open_record({**saved("note"), **change})


def test_errors_never_repeat_what_the_user_wrote() -> None:
    with pytest.raises(RecordError) as caught:
        Task.create(title="Divorce lawyer", due="Divorce day")
    assert "due" in caught.value.explain() and "Divorce" not in caught.value.explain()
    # The original error, which a traceback would show, is not attached either.
    assert caught.value.__cause__ is None and caught.value.__context__ is None


# --- The records --------------------------------------------------------------------------


def test_create_and_change(pretend_clock: PretendClock) -> None:
    task = Task.create(title="Send invoice")
    assert task.id.startswith("task_") and task.status == "open"
    assert task.created_at == task.updated_at == datetime(2026, 3, 16, 9, tzinfo=UTC)

    pretend_clock.move(hours=1)
    done = task.change(status="done")
    assert (done.id, done.status, done.created_at) == (task.id, "done", task.created_at)
    assert done.updated_at > done.created_at
    assert task.status == "open"
    with pytest.raises(RecordError, match="status"):
        task.change(status="Dentist")


@pytest.mark.parametrize("title", ["", "  \n", None])
def test_a_title_is_required(title: str | None) -> None:
    with pytest.raises(RecordError, match="title"):
        Note.create(title=title)


def test_odd_characters_can_be_stored() -> None:
    note = Note.create(title="🙂 नमस्ते", body="broken \ud83d here")
    assert note.title == "🙂 नमस्ते"
    note.body.encode("utf-8")


def test_a_message_that_is_too_long_is_refused_but_an_old_one_opens() -> None:
    with pytest.raises(RecordError, match="has 11 characters. The limit is 10") as caught:
        new_message("conversation_1", "user", "x" * 11, max_chars=10)
    assert "limits.max_message_chars" in caught.value.explain()
    long = new_message("conversation_1", "user", "x" * 11, max_chars=11)
    assert open_record(long.to_dict()) == long


# --- Time ---------------------------------------------------------------------------------


def test_a_night_flight_can_land_before_it_left() -> None:
    """It leaves Tokyo just after midnight and lands in Honolulu on the day before."""
    flight = Event.create(
        title="Flight to Honolulu",
        starts=LocalTime.at(datetime(2026, 3, 27, 0, 5), "Asia/Tokyo"),
        ends=LocalTime.at(datetime(2026, 3, 26, 12, 0), "Pacific/Honolulu"),
    )
    assert flight.ends.local < flight.starts.local
    opened = open_record(flight.to_dict())
    assert isinstance(opened, Event)
    assert (opened.ends.moment - opened.starts.moment).total_seconds() == (6 * 60 + 55) * 60


def test_an_event_must_end_after_it_starts() -> None:
    starts = LocalTime.at(datetime(2026, 3, 27, 10), "Europe/London")
    for zone in ("Europe/London", "Asia/Kolkata"):  # 10:00 in India is earlier than in London
        with pytest.raises(RecordError, match="end after it starts"):
            Event.create(
                title="x", starts=starts, ends=LocalTime.at(datetime(2026, 3, 27, 10), zone)
            )


def test_nine_in_the_morning_stays_nine_when_the_clocks_change() -> None:
    friday = LocalTime.at(datetime(2026, 3, 27, 9), "Europe/London")
    monday = LocalTime.at(datetime(2026, 3, 30, 9), "Europe/London")
    assert (friday.moment.hour, monday.moment.hour) == (9, 8)


def test_a_time_that_the_clocks_skip() -> None:
    skipped = datetime(2026, 3, 29, 1, 30)
    with pytest.raises(NoSuchTimeError, match=r"01:30 on 29 March 2026 does not exist"):
        LocalTime.at(skipped, "Europe/London")
    # But it opens if it was saved, because time zone rules can change later.
    opened = LocalTime.model_validate({"local": skipped, "zone": "Europe/London"})
    assert opened.local == skipped


def test_a_time_that_happens_twice() -> None:
    twice = datetime(2026, 10, 25, 1, 30)
    first = LocalTime.at(twice, "Europe/London")
    second = LocalTime.at(twice, "Europe/London", fold=1)
    assert (second.moment - first.moment).total_seconds() == 3600


@pytest.mark.parametrize(
    "time",
    [
        {"local": "2026-03-17T10:00:00", "zone": "Mars/Base"},
        {"local": "2026-03-17T10:00:00+05:30", "zone": "Asia/Kolkata"},
        {"local": "2026-03-17T10:00:00"},
    ],
)
def test_an_unclear_time_is_refused(time: dict[str, str]) -> None:
    with pytest.raises(RecordError, match="starts"):
        Event.create(title="x", starts=time, ends=time)
