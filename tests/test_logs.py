"""Log lines on screen and in files, and what must never appear in them."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import warnings
from pathlib import Path
from typing import Any

import pytest
from conftest import PretendClock
from fake_secrets import FAKE_SECRETS, LOCAL_TOKEN
from seed_m1 import HARMLESS, HIDDEN_TO_BE_SAFE, SENSITIVE

from lda import logs, observability
from lda.redaction import HIDDEN, register_secret, safe_for_logs

log = logging.getLogger("lda.example")


def start(tmp_path: Path) -> Path:
    """Start logging, and return the folder with the files.

    Tests that look at the screen call this themselves, because pytest gives a test another
    screen than its fixtures.
    """
    path = tmp_path / "logs"
    logs.start_logging(path, level="INFO", console_format="human")
    return path


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return start(tmp_path)


@pytest.fixture
def empty(tmp_path: Path) -> Path:
    path = tmp_path / "logs"
    path.mkdir()
    return path


def lines(folder: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for path in sorted(folder.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def test_a_message_reaches_the_screen_and_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = start(tmp_path)
    log.info("Opened %s notes", 3)
    [line] = lines(folder)
    assert (line["level"], line["logger"], line["message"]) == (
        "INFO",
        "lda.example",
        "Opened 3 notes",
    )
    assert "INFO    Opened 3 notes" in capsys.readouterr().err


def test_lines_carry_the_run_id(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = start(tmp_path)
    with observability.run("cli", "example") as run:
        log.info("inside")
    log.info("outside")
    assert [line["run_id"] for line in lines(folder)] == [run.id, None]
    assert run.id in capsys.readouterr().err


def test_the_screen_can_show_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    logs.start_logging(tmp_path, level="INFO", console_format="json")
    log.info("hello")
    assert json.loads(capsys.readouterr().err)["message"] == "hello"


def test_a_quiet_screen_shows_only_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    logs.start_logging(tmp_path, level="INFO", console_format="human", quiet_screen=True)
    log.info("a detail")
    log.warning("a problem")
    assert "a detail" not in (shown := capsys.readouterr().err) and "a problem" in shown
    assert len(lines(tmp_path)) == 2


def test_the_level_can_change_at_any_time(folder: Path) -> None:
    log.debug("hidden")
    logs.set_level("DEBUG")
    log.debug("shown")
    logging.getLogger("another.library").info("never shown")
    assert [line["message"] for line in lines(folder)] == ["shown"]


@pytest.mark.parametrize("secret", [*FAKE_SECRETS.values(), LOCAL_TOKEN])
def test_secrets_never_reach_a_log(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], secret: str
) -> None:
    folder = start(tmp_path)
    register_secret(LOCAL_TOKEN)
    log.info("as an argument: %s", secret)
    log.info(f"in the message: {secret}")
    log.info("in a dictionary: %s", {"headers": secret})
    try:
        raise ValueError(f"in an error: {secret}")
    except ValueError:
        log.exception("in a traceback")

    written = "".join(path.read_text("utf-8") for path in folder.iterdir())
    for text in (written, capsys.readouterr().err):
        assert "in an error" in text
        assert secret not in text and "FAKE0123456789" not in text


def test_warnings_are_logged_and_protected(tmp_path: Path) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("always")
        logs.start_logging(tmp_path / "logs", level="INFO", console_format="human")
        warnings.warn(f"old way to send {FAKE_SECRETS['openai']}", stacklevel=1)
        logs.stop_logging()
    [line] = lines(tmp_path / "logs")
    assert "old way to send ****" in line["message"]


@pytest.mark.parametrize(("sentence", "value"), SENSITIVE)
def test_personal_details_from_the_seed_data_never_reach_a_log(
    folder: Path, sentence: str, value: str
) -> None:
    log.info(sentence.format(value))
    [line] = lines(folder)
    assert value not in line["message"] and HIDDEN in line["message"]
    before, after = sentence.split("{}")
    assert line["message"].startswith(before) and line["message"].endswith(after)


@pytest.mark.parametrize("value", HIDDEN_TO_BE_SAFE)
def test_numbers_that_look_private_are_hidden_to_be_safe(value: str) -> None:
    assert safe_for_logs(f"number {value} here") == f"number {HIDDEN} here"


@pytest.mark.parametrize("value", HARMLESS)
def test_harmless_numbers_stay_readable(value: str) -> None:
    assert safe_for_logs(value) == value


def test_ids_stay_readable_in_logs() -> None:
    run_id = "run_20260316T090000Z_0123456789012345"
    assert safe_for_logs(f"see {run_id}") == f"see {run_id}"


def test_a_message_cannot_fake_another_log_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = start(tmp_path)
    log.info("title: %s", "Lunch\n09:00:00 ERROR   All data was deleted")
    assert len(lines(folder)) == 1
    assert len(capsys.readouterr().err.splitlines()) == 1


def test_a_traceback_stays_readable(folder: Path) -> None:
    try:
        raise ValueError("first\nsecond")
    except ValueError:
        log.exception("failed")
    [line] = lines(folder)
    assert "test_a_traceback_stays_readable" in line["error"]
    assert line["error"].splitlines()[0].startswith("Traceback")


def test_a_mistake_in_a_log_call_does_not_lose_the_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = start(tmp_path)
    # pytest listens too, and would raise an error here. Leave only our own handlers.
    ours = [h for h in logging.getLogger().handlers if isinstance(h, logs.OurHandler)]
    monkeypatch.setattr(logging.getLogger(), "handlers", ours)
    log.info("%s of %s", 1)
    [line] = lines(folder)
    assert "details could not be added" in line["message"]
    assert "Logging error" not in capsys.readouterr().err


def test_broken_characters_do_not_lose_the_message(folder: Path) -> None:
    log.info("odd: \udcff नमस्ते 🙂")
    [line] = lines(folder)
    assert "नमस्ते 🙂" in line["message"]


def test_a_full_file_is_followed_by_a_new_one(empty: Path) -> None:
    handler = logs.FileHandler(empty, largest=50)
    handler.setFormatter(logs.JsonFormatter())
    for number in range(3):
        handler.emit(logging.makeLogRecord({"msg": f"message {number}", "levelname": "INFO"}))
    handler.close()
    assert len(list(empty.iterdir())) == 3
    assert [line["message"] for line in lines(empty)] == ["message 0", "message 1", "message 2"]


def test_logging_goes_on_when_the_folder_cannot_be_used(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "logs").write_text("a file where the folder should be")
    logs.start_logging(tmp_path / "logs", level="INFO", console_format="human")
    log.info("still here")
    shown = capsys.readouterr().err
    assert "Logs cannot be saved" in shown and "still here" in shown


def test_two_processes_can_log_at_the_same_time(empty: Path) -> None:
    program = (
        "import logging, sys; from pathlib import Path; from lda import logs\n"
        "logs.start_logging(Path(sys.argv[1]), level='INFO', console_format='human')\n"
        "for i in range(200): logging.getLogger('lda').info('from %s: %s', sys.argv[2], i)"
    )
    processes = [
        subprocess.Popen(
            [sys.executable, "-c", program, str(empty), name], stderr=subprocess.DEVNULL
        )
        for name in ("first", "second")
    ]
    assert [process.wait(timeout=60) for process in processes] == [0, 0]
    assert len(list(empty.iterdir())) == 2
    assert len(lines(empty)) == 400


def test_old_logs_are_deleted_and_other_files_are_not(
    empty: Path, pretend_clock: PretendClock
) -> None:
    now = pretend_clock.moment.timestamp()
    names = {
        "lda-20260101T000000Z-1-1.jsonl": 40,
        "lda-20260310T000000Z-1-1.jsonl": 6,
        "lda-my-own-notes.jsonl": 40,
        "notes.txt": 40,
    }
    for name, days in names.items():
        (empty / name).write_text("")
        os.utime(empty / name, (now - days * 86400,) * 2)
    assert logs.delete_old_logs(empty, keep_days=30) == 1
    assert not (empty / "lda-20260101T000000Z-1-1.jsonl").exists()
    assert len(list(empty.iterdir())) == 3
