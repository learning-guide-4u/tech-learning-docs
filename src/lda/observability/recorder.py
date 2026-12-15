"""Writes one file for each run, with one JSON entry on each line.

A run is one thing the user or the system asked for: a command now, and later a request, a
job or an assistant at work. A run started inside another run remembers its parent.

Two promises:
  - Recording never stops the work. If the disk is full, the app carries on.
  - No personal content. Entries hold IDs, numbers, times and labels from a fixed list.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from dataclasses import dataclass
from decimal import Decimal
from functools import wraps
from pathlib import Path
from typing import IO, Any, Literal

import lda
from lda import clock
from lda.errors import LdaError
from lda.ids import new_run_id, run_date
from lda.redaction import safe_for_logs

ENTRY_VERSION = 1

Status = Literal["started", "ok", "error", "cancelled", "waiting", "retrying"]

# The only labels an entry may carry. Adding one is a decision: it must never hold anything
# the user wrote, such as a title, a message or a file name.
APPROVED_LABELS = frozenset({"app_version", "mode", "reason", "settings", "source", "waiting"})

# The tests turn this on. A mistake in our own code, such as an unapproved label, then
# raises an error. In real use the entry is written without the mistake.
STRICT = False

NAME = re.compile(r"[A-Za-z0-9_.:/{}-]{1,80}")
LONGEST_LABEL = 100

GUIDE = """\
This folder records what the assistant did. Nothing here is sent anywhere.

  <day>/<run id>.jsonl   one file for each run, one JSON entry on each line (days are in UTC)

The easy way to read it:
  lda runs list            recent runs, newest first
  lda runs show <run id>   everything that happened in one run

Entries hold times, durations, results and costs, never your notes, messages or keys.
It is safe to delete old days. The setting observability.retention_days does it for you.
"""

log = logging.getLogger(__name__)
_current: ContextVar[Run | None] = ContextVar("current_run", default=None)


@dataclass(frozen=True)
class Cost:
    """An exact amount of money. It uses Decimal, because 0.1 + 0.2 is not 0.3 with floats."""

    amount: Decimal
    currency: str = "USD"

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite() or self.amount < 0:
            raise ValueError("A cost must be a Decimal that is zero or more.")


class Recorder:
    """Knows where files go, and copes when they cannot be written."""

    def __init__(self, folder: Path | None) -> None:
        self.folder = folder
        self.lost = 0
        if folder is not None:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "README.txt").write_text(GUIDE, encoding="utf-8")
            except OSError as error:
                self.failed(error)

    def failed(self, error: Exception) -> None:
        self.lost += 1
        if self.lost == 1:  # Say it once, not thousands of times
            log.warning("Run records cannot be saved: %s", type(error).__name__)


_recorder = Recorder(None)


def configure(folder: Path | None) -> Recorder:
    """Choose where records go. None means nowhere, for example when the drive is missing."""
    global _recorder
    _recorder = Recorder(folder)
    return _recorder


class Run:
    def __init__(self, recorder: Recorder, kind: str, name: str, parent_id: str | None) -> None:
        self.id = new_run_id()
        self.parent_id = parent_id
        self.kind = kind
        self.name = name
        self._recorder = recorder
        self._lock = threading.Lock()  # Several threads may work on one run
        self._file: IO[str] | None = None
        self._count = 0

    def record(
        self,
        name: str,
        *,
        status: Status = "ok",
        duration_ms: float | None = None,
        cost: Cost | None = None,
        measures: Mapping[str, int | float] | None = None,
        attrs: Mapping[str, str | Sequence[str]] | None = None,
        error: BaseException | None = None,
    ) -> None:
        """Write one entry.

        measures: numbers, such as counts, sizes or tokens.
        attrs: short labels. Only the names in APPROVED_LABELS are allowed.
        error: only its type and code are kept, because its message could hold user content.
        """
        self._write("event", name, status, duration_ms, cost, measures, attrs, error)

    @contextmanager
    def step(self, name: str) -> Iterator[None]:
        """Time one part of the run and record how it ended."""
        started = clock.monotonic()
        try:
            yield
        except BaseException as error:
            self._write("step", name, result_of(error), since(started), error=error)
            raise
        self._write("step", name, "ok", since(started))

    def _write(
        self,
        entry_type: str,
        name: str,
        status: Status,
        duration_ms: float | None = None,
        cost: Cost | None = None,
        measures: Mapping[str, int | float] | None = None,
        attrs: Mapping[str, str | Sequence[str]] | None = None,
        error: BaseException | None = None,
    ) -> None:
        if self._recorder.folder is None:
            return
        try:
            entry: dict[str, Any] = {
                "v": ENTRY_VERSION,
                "run_id": self.id,
                "parent_run_id": self.parent_id,
                "type": entry_type,
                "kind": self._checked_name(self.kind),
                "name": self._checked_name(name),
                "status": status,
            }
            if duration_ms is not None:
                entry["duration_ms"] = round(duration_ms, 3)
            if cost is not None:
                entry["cost"] = {"amount": format(cost.amount, "f"), "currency": cost.currency}
            if measures:
                entry["measures"] = self._checked_measures(measures)
            if attrs:
                entry["attrs"] = self._checked_labels(attrs)
            if error is not None:
                code = error.code if isinstance(error, LdaError) else "unexpected"
                entry["error"] = {"code": code, "type": type(error).__name__}
            with self._lock:
                # Numbered and timed inside the lock, so the order in the file is the real one.
                self._count += 1
                entry |= {"seq": self._count, "ts": clock.to_text(clock.now())}
                self._append(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as problem:
            if STRICT and not isinstance(problem, OSError):
                raise
            self._recorder.failed(problem)

    def _append(self, line: str) -> None:
        if self._file is None:
            assert self._recorder.folder is not None
            folder = self._recorder.folder / run_date(self.id).isoformat()
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{self.id}.jsonl"
            self._file = open(path, "a", encoding="utf-8", newline="\n")  # noqa: SIM115
        self._file.write(line)
        self._file.flush()  # So the entry survives if the program is killed

    def close(self) -> None:
        with self._lock:
            if self._file is not None:
                try:
                    self._file.close()
                except OSError as error:
                    self._recorder.failed(error)
                self._file = None  # A late entry simply opens the file again

    def _checked_name(self, name: str) -> str:
        if NAME.fullmatch(name):
            return name
        if STRICT:
            raise ValueError(f"Not a valid name for an entry: {name!r}")
        return "invalid_name"

    def _checked_measures(self, measures: Mapping[str, int | float]) -> dict[str, int | float]:
        checked = {}
        for name, value in measures.items():
            is_number = isinstance(value, int | float) and not isinstance(value, bool)
            if is_number and math.isfinite(value) and NAME.fullmatch(name):
                checked[name] = value
            elif STRICT:
                raise ValueError(f"A measure must be a number with a simple name: {name!r}")
        return checked

    def _checked_labels(
        self, attrs: Mapping[str, str | Sequence[str]]
    ) -> dict[str, str | list[str]]:
        checked: dict[str, str | list[str]] = {}
        for name, value in attrs.items():
            if name in APPROVED_LABELS:
                if isinstance(value, str):
                    checked[name] = short(value)
                else:
                    checked[name] = [short(item) for item in value]
            elif STRICT:
                raise ValueError(f"{name!r} is not in APPROVED_LABELS.")
        return checked


def short(text: str) -> str:
    return safe_for_logs(text)[:LONGEST_LABEL]


def since(started: float) -> float:
    return (clock.monotonic() - started) * 1000


def result_of(error: BaseException) -> Status:
    stopped = (asyncio.CancelledError, KeyboardInterrupt, GeneratorExit)
    return "cancelled" if isinstance(error, stopped) else "error"


@contextmanager
def run(kind: str, name: str, *, parent_id: str | None = None) -> Iterator[Run]:
    """Start a run. Everything recorded inside the "with" block belongs to it.

    parent_id is needed only when the parent is no longer active, for example when a queued
    job starts long after the request that created it.
    """
    outer = _current.get()
    if parent_id is None and outer is not None:
        parent_id = outer.id
    this = Run(_recorder, kind, name, parent_id)
    started = clock.monotonic()
    # Written straight away: a run with a start but no end is how we notice a crash.
    this._write("start", name, "started", attrs={"app_version": lda.__version__})
    token = _current.set(this)
    try:
        yield this
    except BaseException as error:
        this._write("end", name, result_of(error), since(started), error=error)
        raise
    else:
        this._write("end", name, "ok", since(started))
    finally:
        _current.reset(token)
        this.close()


def record(name: str, **details: Any) -> None:
    """Record an entry in the current run, or in a small run of its own if there is none."""
    current = _current.get()
    if current is not None:
        current.record(name, **details)
    else:
        with run("app", name) as own:
            own.record(name, **details)


def current_run_id() -> str | None:
    current = _current.get()
    return current.id if current else None


def in_current_run[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    """Wrap a function given to a thread pool, so that it still belongs to the current run.

    asyncio tasks and asyncio.to_thread do this by themselves. Thread pools do not.
    """
    context = copy_context()

    @wraps(function)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
        # A copy for each call, because one context cannot be used by two threads at once.
        return context.copy().run(function, *args, **kwargs)

    return wrapped
