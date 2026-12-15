"""Finds and reads the records of past runs."""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from lda import clock
from lda.errors import LdaError
from lda.ids import RUN_ID, run_date

DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class RunNotFoundError(LdaError):
    code = "run_not_found"


@dataclass
class PastRun:
    id: str
    parent_id: str | None = None
    kind: str = "?"
    name: str = "?"
    # "unfinished" means there is no end: the run is still going, or the program was stopped.
    status: str = "unfinished"
    started: str = "?"
    duration_ms: float | None = None
    costs: dict[str, Decimal] = field(default_factory=dict)  # Total for each currency
    entries: list[dict[str, Any]] = field(default_factory=list)
    damaged_lines: int = 0


def read_run(folder: Path, run_id: str) -> PastRun:
    path = folder / run_date(run_id).isoformat() / f"{run_id}.jsonl"
    try:
        content = path.read_bytes()
    except FileNotFoundError:
        raise RunNotFoundError(
            "There is no record of that run.",
            hint="It may have been deleted because of observability.retention_days.",
        ) from None

    result = PastRun(run_id)
    for line in content.splitlines():
        try:
            add_entry(result, json.loads(line))
        except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
            # For example the last line, if the power failed while it was being written.
            result.damaged_lines += 1
    return result


def add_entry(result: PastRun, entry: dict[str, Any]) -> None:
    # Read the cost first: if it is damaged, the whole line is counted as damaged.
    cost: dict[str, str] = entry.get("cost") or {"amount": "0", "currency": ""}
    amount, currency = Decimal(cost["amount"]), cost["currency"]
    if entry["type"] == "start":
        result.kind, result.name, result.started = entry["kind"], entry["name"], entry["ts"]
        result.parent_id = entry["parent_run_id"]
    elif entry["type"] == "end":
        result.status, result.duration_ms = entry["status"], entry["duration_ms"]
    if currency:
        result.costs[currency] = result.costs.get(currency, Decimal(0)) + amount
    result.entries.append(entry)


def days(folder: Path) -> list[Path]:
    """The daily folders, newest first. Anything that is not ours is left out."""
    if not folder.is_dir():
        return []
    return sorted((day for day in folder.iterdir() if DAY.fullmatch(day.name)), reverse=True)


def list_runs(folder: Path) -> Iterator[PastRun]:
    """Past runs, newest first. Files are read one at a time, so stop whenever you like."""
    for day in days(folder):
        for path in sorted(day.glob("run_*.jsonl"), reverse=True):
            if RUN_ID.fullmatch(path.stem):
                yield read_run(folder, path.stem)


def children_of(folder: Path, run_id: str) -> list[PastRun]:
    """Runs started by this run, on the same day or the next."""
    first = run_date(run_id)
    nearby = {first.isoformat(), (first + timedelta(days=1)).isoformat()}
    wanted = f'"parent_run_id": "{run_id}"'.encode()
    return [
        read_run(folder, path.stem)
        for day in reversed(days(folder))
        if day.name in nearby
        for path in sorted(day.glob("run_*.jsonl"))
        # A quick look at the text first, so that only the right files are read properly.
        if RUN_ID.fullmatch(path.stem) and wanted in path.read_bytes()
    ]


def delete_old_runs(folder: Path, keep_days: int) -> int:
    """Delete whole days older than the limit, and return how many were deleted."""
    oldest = clock.now().date() - timedelta(days=keep_days)
    deleted = 0
    for day in days(folder):
        try:
            is_old = date.fromisoformat(day.name) < oldest
        except ValueError:
            continue  # It looks like a date but is not one, such as 2026-99-99
        if is_old:
            shutil.rmtree(day, ignore_errors=True)
            deleted += not day.exists()
    return deleted
