"""The things the user owns: tasks, events, notes, conversations and messages.

This package knows nothing about settings, logging or storage. M2 saves these records.

Files in this package:
    records.py  what all records share, and how old versions are opened
    time.py     local times with a time zone
    models.py   the records themselves
"""

from lda.domain.models import Conversation, Event, Message, Note, Task, new_message
from lda.domain.records import Record, RecordError, open_record
from lda.domain.time import LocalTime

__all__ = [
    "Conversation",
    "Event",
    "LocalTime",
    "Message",
    "Note",
    "Record",
    "RecordError",
    "Task",
    "new_message",
    "open_record",
]
