"""The records the user owns. The words are defined in docs/GLOSSARY.md."""

from __future__ import annotations

from datetime import date
from typing import Annotated, ClassVar, Literal, Self

from pydantic import AfterValidator, BeforeValidator, model_validator

from lda.domain.records import Record, RecordError
from lda.domain.time import LocalTime
from lda.text import make_storable


def _storable(value: object) -> object:
    # Runs before pydantic, which refuses text that contains broken characters.
    return make_storable(value) if isinstance(value, str) else value


def _not_empty(value: str) -> str:
    if not value.strip():
        raise ValueError("it cannot be empty")
    return value


Text = Annotated[str, BeforeValidator(_storable)]
Title = Annotated[Text, AfterValidator(_not_empty)]


class Task(Record):
    KIND: ClassVar[str] = "task"

    title: Title
    details: Text = ""
    status: Literal["open", "done"] = "open"
    due: date | None = None


class Event(Record):
    KIND: ClassVar[str] = "event"

    title: Title
    starts: LocalTime
    ends: LocalTime  # It has its own time zone: a flight can land in another country
    location: Text = ""
    details: Text = ""

    @model_validator(mode="after")
    def _ends_after_it_starts(self) -> Self:
        # Compare exact moments. The local clock may show an earlier time at the end.
        if self.ends.moment <= self.starts.moment:
            raise ValueError("it must end after it starts")
        return self


class Note(Record):
    KIND: ClassVar[str] = "note"

    title: Title
    body: Text = ""


class Conversation(Record):
    KIND: ClassVar[str] = "conversation"

    title: Title


class Message(Record):
    KIND: ClassVar[str] = "message"

    conversation_id: str
    role: Literal["user", "assistant", "system", "tool"]
    text: Text


def new_message(
    conversation_id: str,
    role: Literal["user", "assistant", "system", "tool"],
    text: str,
    *,
    max_chars: int,
) -> Message:
    """Create a message. max_chars comes from the live setting limits.max_message_chars.

    The limit is checked here and not in Message, so that lowering it later does not make
    older, longer messages impossible to open.
    """
    if len(text) > max_chars:
        raise RecordError(
            f"This message has {len(text)} characters. The limit is {max_chars}.",
            hint="Shorten it, or raise the setting limits.max_message_chars.",
        )
    return Message.create(conversation_id=conversation_id, role=role, text=text)


RECORD_TYPES: dict[str, type[Record]] = {
    record_type.KIND: record_type for record_type in (Task, Event, Note, Conversation, Message)
}
