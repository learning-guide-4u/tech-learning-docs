"""What every record has in common, and how records from older versions are opened.

A saved record says which version of its layout it uses. When the layout changes, we raise
the version and add a small function that turns the old layout into the new one. Opening a
record runs these one after the other, so a note from the first release always opens:

    version 1 --upgrade--> version 2 --upgrade--> version 3

To change a record:
    1. change its fields in models.py
    2. raise its VERSION by one
    3. add a function to its UPGRADES, under the old version number
    4. save an example of the new version in tests/fixtures/records, and never edit old ones
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from copy import deepcopy
from datetime import UTC
from typing import Annotated, Any, ClassVar, Self

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, ValidationError

from lda import clock
from lda.errors import LdaError
from lda.ids import new_record_id

Upgrade = Callable[[dict[str, Any]], dict[str, Any]]
Moment = Annotated[AwareDatetime, AfterValidator(lambda value: value.astimezone(UTC))]


class RecordError(LdaError):
    """A record is wrong. The message names the fields but never repeats their content."""

    code = "invalid_record"


class Record(BaseModel):
    # hide_input_in_errors: pydantic's own errors would otherwise contain the user's text.
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    KIND: ClassVar[str]
    VERSION: ClassVar[int] = 1
    UPGRADES: ClassVar[Mapping[int, Upgrade]] = {}

    id: str
    created_at: Moment
    updated_at: Moment

    @classmethod
    def create(cls, **fields: Any) -> Self:
        """Make a new record, with a new ID and the current time."""
        now = clock.now()
        return build(
            cls, {"id": new_record_id(cls.KIND), "created_at": now, "updated_at": now, **fields}
        )

    def change(self, **fields: Any) -> Self:
        """A copy with some fields changed. The original stays as it was."""
        return build(type(self), {**dict(self), "updated_at": clock.now(), **fields})

    def to_dict(self) -> dict[str, Any]:
        """The form to save: plain values, with the kind and the version."""
        return {
            "kind": self.KIND,
            "schema_version": self.VERSION,
            **self.model_dump(mode="json"),
        }


def build[R: Record](record_type: type[R], fields: Mapping[str, Any]) -> R:
    problem = None
    try:
        return record_type.model_validate(dict(fields))
    except ValidationError as error:
        details = []
        for item in error.errors(include_input=False, include_url=False):
            field = ".".join(str(part) for part in item["loc"]) or record_type.KIND
            details.append(f"{field}: {item['msg'].removeprefix('Value error, ')}")
        problem = "; ".join(details)
    raise RecordError(f"This {record_type.KIND} is not valid. {problem}.")


def open_record(
    saved: Mapping[str, Any], types: Mapping[str, type[Record]] | None = None
) -> Record:
    """Turn a saved record into a current one, upgrading it if it is old."""
    if types is None:
        from lda.domain.models import RECORD_TYPES

        types = RECORD_TYPES
    content = deepcopy(dict(saved))  # Never change what the caller has
    kind, version = content.pop("kind", None), content.pop("schema_version", None)

    record_type = types.get(kind) if isinstance(kind, str) else None
    if record_type is None:
        raise RecordError("This record is of an unknown kind.")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise RecordError(f"This {kind} does not say which version it is.")
    if version > record_type.VERSION:
        raise RecordError(
            f"This {kind} was saved by a newer version of the app.",
            hint="Update the app to open it. The saved copy has not been changed.",
        )
    for step in range(version, record_type.VERSION):
        content = record_type.UPGRADES[step](content)
    return build(record_type, content)
