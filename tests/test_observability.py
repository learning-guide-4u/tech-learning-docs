"""The records of what the assistant did."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from conftest import PretendClock
from fake_secrets import FAKE_SECRETS

from lda import observability
from lda.errors import LdaError
from lda.ids import InvalidIdError, run_date
from lda.observability import Cost, recorder
from lda.observability.reader import (
    RunNotFoundError,
    children_of,
    delete_old_runs,
    list_runs,
    read_run,
)


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    path = tmp_path / "observability"
    observability.configure(path)
    return path


def file_of(folder: Path, run_id: str) -> Path:
    return folder / run_date(run_id).isoformat() / f"{run_id}.jsonl"


def test_a_run_records_everything_the_brief_asks_for(
    folder: Path, pretend_clock: PretendClock
) -> None:
    with observability.run("agent", "planner") as run:
        pretend_clock.move(seconds=2)
        run.record(
            "llm.call",
            duration_ms=1500,
            cost=Cost(Decimal("0.0031")),
            measures={"input_tokens": 1200, "output_tokens": 80},
        )
    past = read_run(folder, run.id)
    assert (past.kind, past.name, past.status) == ("agent", "planner", "ok")
    assert past.duration_ms == 2000
    start, call, end = past.entries
    assert call == {
        "v": 1,
        "run_id": run.id,
        "parent_run_id": None,
        "seq": 2,
        "ts": "2026-03-16T09:00:02.000Z",
        "type": "event",
        "kind": "agent",
        "name": "llm.call",
        "status": "ok",
        "duration_ms": 1500,
        "cost": {"amount": "0.0031", "currency": "USD"},
        "measures": {"input_tokens": 1200, "output_tokens": 80},
    }
    assert (start["type"], end["type"]) == ("start", "end")
    assert "app_version" in start["attrs"]


def test_a_failed_run_keeps_the_type_of_the_error_but_not_its_text(folder: Path) -> None:
    class CalendarError(LdaError):
        code = "calendar"

    with (
        pytest.raises(CalendarError),
        observability.run("agent", "calendar") as run,
        run.step("find-slot"),
    ):
        raise CalendarError("No time for 'Divorce lawyer'")
    past = read_run(folder, run.id)
    assert past.status == "error"
    assert [entry["status"] for entry in past.entries] == ["started", "error", "error"]
    assert past.entries[-1]["error"] == {"code": "calendar", "type": "CalendarError"}
    assert "Divorce" not in file_of(folder, run.id).read_text()


@pytest.mark.parametrize("error", [KeyboardInterrupt, asyncio.CancelledError])
def test_a_stopped_run_is_cancelled_not_failed(folder: Path, error: type[BaseException]) -> None:
    with pytest.raises(error), observability.run("cli", "run") as run:
        raise error
    assert read_run(folder, run.id).status == "cancelled"


def test_a_run_inside_a_run_remembers_its_parent(folder: Path) -> None:
    with observability.run("request", "chat") as parent:
        assert observability.current_run_id() == parent.id
        with observability.run("agent", "planner") as child:
            assert observability.current_run_id() == child.id
        assert observability.current_run_id() == parent.id
    assert observability.current_run_id() is None
    assert read_run(folder, child.id).parent_id == parent.id
    assert [run.id for run in children_of(folder, parent.id)] == [child.id]


def test_a_job_that_starts_after_midnight_is_still_found(
    folder: Path, pretend_clock: PretendClock
) -> None:
    with observability.run("request", "chat") as parent:
        pass
    pretend_clock.move(hours=20)
    with observability.run("job", "index", parent_id=parent.id) as job:
        pass
    assert [run.id for run in children_of(folder, parent.id)] == [job.id]


def test_asyncio_tasks_keep_their_own_run(folder: Path) -> None:
    async def work(name: str) -> tuple[str, str | None]:
        with observability.run("agent", name) as run:
            await asyncio.sleep(0)
            return run.id, await asyncio.to_thread(observability.current_run_id)

    async def both() -> list[tuple[str, str | None]]:
        return list(await asyncio.gather(work("one"), work("two")))

    for started, seen in asyncio.run(both()):
        assert started == seen


def test_a_thread_pool_needs_in_current_run(folder: Path) -> None:
    def note(number: int) -> str | None:
        observability.record("step", measures={"number": number})
        return observability.current_run_id()

    with ThreadPoolExecutor(4) as pool, observability.run("agent", "many") as run:
        seen = set(pool.map(observability.in_current_run(note), range(100)))
    assert seen == {run.id}
    entries = read_run(folder, run.id).entries
    assert [entry["seq"] for entry in entries] == list(range(1, 103))


def test_recording_outside_a_run_makes_a_small_run(folder: Path) -> None:
    observability.record("retention", measures={"deleted": 2})
    [past] = list_runs(folder)
    assert (past.kind, past.name, len(past.entries)) == ("app", "retention", 3)


def test_costs_are_added_exactly_for_each_currency(folder: Path) -> None:
    with observability.run("agent", "planner") as run:
        for _ in range(10):
            run.record("llm.call", cost=Cost(Decimal("0.1")))
        run.record("llm.call", cost=Cost(Decimal("0.0000001")))
        run.record("llm.call", cost=Cost(Decimal(5), "INR"))
    assert "e-" not in file_of(folder, run.id).read_text().lower().replace("e-0", "")
    assert read_run(folder, run.id).costs == {"USD": Decimal("1.0000001"), "INR": Decimal(5)}


@pytest.mark.parametrize("amount", [0.1, Decimal("-1"), Decimal("NaN")])
def test_a_cost_must_be_an_exact_amount(amount: Any) -> None:
    with pytest.raises(ValueError, match="Decimal"):
        Cost(amount)


@pytest.mark.parametrize(
    "details",
    [
        {"attrs": {"title": "Dentist"}},
        {"measures": {"size": "Dentist"}},
        {"measures": {"size": float("nan")}},
        {"measures": {"done": True}},
        {"name": "Dentist on Monday"},
    ],
)
def test_user_content_is_refused(
    folder: Path, monkeypatch: pytest.MonkeyPatch, details: dict[str, Any]
) -> None:
    details = {"name": "step", **details}
    with observability.run("agent", "planner") as run:
        with pytest.raises(ValueError, match=r"APPROVED_LABELS|number|valid name"):
            run.record(**details)
        # In real use the app carries on, without the content.
        monkeypatch.setattr(recorder, "STRICT", False)
        run.record(**details)
    assert "Dentist" not in file_of(folder, run.id).read_text()
    assert len(read_run(folder, run.id).entries) == 3


@pytest.mark.parametrize("secret", [*FAKE_SECRETS.values(), "meera.iyer@lumora.example"])
def test_secrets_in_labels_are_hidden(folder: Path, secret: str) -> None:
    with observability.run("agent", "planner") as run:
        run.record("step", attrs={"reason": secret, "settings": [secret], "mode": "x" * 500})
    attrs = read_run(folder, run.id).entries[1]["attrs"]
    assert secret not in json.dumps(attrs)
    assert len(attrs["mode"]) == 100


def test_a_killed_program_leaves_a_readable_unfinished_run(folder: Path) -> None:
    program = (
        "import os, sys; from pathlib import Path; from lda import observability as o\n"
        "o.configure(Path(sys.argv[1]))\n"
        "with o.run('job', 'index') as run:\n"
        "    run.record('file.read', measures={'bytes': 10}); print(run.id, flush=True)\n"
        "    os._exit(9)"
    )
    result = subprocess.run(
        [sys.executable, "-c", program, str(folder)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 9
    past = read_run(folder, result.stdout.strip())
    assert past.status == "unfinished"
    assert [entry["name"] for entry in past.entries] == ["index", "file.read"]


def test_damaged_lines_are_counted_and_the_rest_is_shown(folder: Path) -> None:
    with observability.run("job", "index") as run:
        pass
    damaged = [b'{"v": 1, "type": "eve', b"\xff\x00", b"5", b"{}", b'{"type":"x","cost":{"a":1}}']
    with file_of(folder, run.id).open("ab") as file:
        file.write(b"\n".join(damaged))
    past = read_run(folder, run.id)
    assert past.status == "ok"
    assert (len(past.entries), past.damaged_lines) == (2, 5)


def test_a_full_disk_never_stops_the_work(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    blocked = tmp_path / "observability"
    blocked.write_text("a file where the folder should be")
    result = observability.configure(blocked)
    done = []
    for number in range(3):
        with observability.run("job", "index"):
            done.append(number)
    assert done == [0, 1, 2]
    assert result.lost > 3
    assert len(caplog.records) == 1  # Said once, not each time


def test_nothing_is_written_without_a_folder(tmp_path: Path) -> None:
    observability.configure(None)
    with observability.run("job", "index") as run:
        run.record("step")
        assert observability.current_run_id() == run.id
    assert not list(tmp_path.rglob("*.jsonl"))


def test_runs_are_listed_newest_first(folder: Path, pretend_clock: PretendClock) -> None:
    ids = []
    for _ in range(3):
        with observability.run("cli", "doctor") as run:
            ids.append(run.id)
        pretend_clock.move(hours=10)
    (folder / "2026-03-16" / "run_mine.jsonl").write_text("not ours")
    assert [past.id for past in list_runs(folder)] == ids[::-1]


def test_a_missing_run_is_explained(folder: Path) -> None:
    with pytest.raises(RunNotFoundError, match="no record"):
        read_run(folder, "run_20260316T090000Z_0123456789abcdef")
    with pytest.raises(InvalidIdError):
        read_run(folder, "../../secrets")


def test_old_days_are_deleted_and_other_folders_are_not(
    folder: Path, pretend_clock: PretendClock
) -> None:
    for name in ("2025-12-01", "2026-02-14", "2026-03-16", "2026-99-99", "my-notes"):
        (folder / name).mkdir()
        (folder / name / "run.jsonl").write_text("")
    assert delete_old_runs(folder, keep_days=30) == 1  # 14 February is exactly 30 days ago
    left = {path.name for path in folder.iterdir()}
    assert left == {"2026-02-14", "2026-03-16", "2026-99-99", "my-notes", "README.txt"}


def test_the_folder_explains_itself(folder: Path) -> None:
    assert "lda runs list" in (folder / "README.txt").read_text()
