"""The commands, as a person would use them."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest
from fake_secrets import FAKE_SECRETS, LOCAL_TOKEN, TOKEN_LINE
from typer.testing import CliRunner, Result

from lda import cli, clock, observability
from lda.observability import Cost
from lda.observability.reader import list_runs
from lda.settings.loader import load_settings
from lda.settings.model import SETTINGS, value_of
from lda.storage.location import open_data_folder


def lda(*words: str, expect: int = 0) -> Result:
    result = CliRunner().invoke(cli.cli, list(words))
    assert result.exit_code == expect, result.output
    return result


def data_folder() -> Path:
    return load_settings().settings.storage.data_dir


def wait_until(is_true: Callable[[], bool]) -> None:
    deadline = clock.monotonic() + 30
    while not is_true():
        assert clock.monotonic() < deadline, "Waited too long."
        time.sleep(0.1)


def test_init_creates_everything_once(isolated_home: Path) -> None:
    assert lda("init").output.count("Created") == 2
    before = (isolated_home / ".env").read_text()
    assert lda("init").output.count("Kept") == 2
    assert (isolated_home / ".env").read_text() == before
    assert "Everything is fine" in lda("doctor").output


def test_a_home_folder_that_cannot_be_made_is_explained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "file").write_text("")
    monkeypatch.setenv("LDA_HOME", str(tmp_path / "file"))
    for words in (["init"], ["doctor"], ["config", "set", "logging.level", "DEBUG"]):
        assert "Cannot write to" in lda(*words, expect=1).output


def test_init_options_exclude_each_other() -> None:
    assert "not both" in lda("init", "--new-data", "--use-existing", expect=2).output


def test_a_mistake_is_explained_without_a_traceback(isolated_home: Path) -> None:
    (isolated_home / "config.toml").write_text('[logging]\nlevle = "INFO"')
    output = lda("config", "check", expect=1).output
    assert 'Did you mean "logging.level"?' in output
    assert "Traceback" not in output


def test_the_path_can_be_corrected_while_the_drive_is_missing(tmp_path: Path) -> None:
    lda("init")
    data_folder().rename(tmp_path / "moved")

    assert "was not found" in lda("runs", "list", expect=1).output
    output = lda("doctor", expect=1).output
    assert "Home folder" in output and "was not found" in output

    lda("config", "set", "storage.data_dir", str(tmp_path / "moved"))
    assert "Everything is fine" in lda("doctor").output


def test_starting_again_with_new_data(tmp_path: Path) -> None:
    lda("init")
    data_folder().rename(tmp_path / "lost")
    lda("init", expect=1)
    lda("init", "--new-data")
    lda("doctor")


def test_using_other_data_must_be_confirmed(tmp_path: Path) -> None:
    open_data_folder(tmp_path / "other-home", tmp_path / "other")
    lda("init")
    lda("config", "set", "storage.data_dir", str(tmp_path / "other"))
    assert "--use-existing" in lda("doctor", expect=1).output
    lda("init", "--use-existing")
    lda("doctor")


def test_config_show_lists_everything_but_no_secret(isolated_home: Path) -> None:
    (isolated_home / ".env").write_text(TOKEN_LINE + LOCAL_TOKEN)
    output = lda("--set", "logging.level=ERROR", "config", "show").output
    assert all(name in output for name in SETTINGS)
    assert "ERROR" in output and "--set" in output
    assert LOCAL_TOKEN not in output
    # --set is for one run only
    assert "--set" not in lda("config", "show").output


def test_config_set_says_when_the_change_applies(monkeypatch: pytest.MonkeyPatch) -> None:
    assert "within two seconds" in lda("config", "set", "logging.level", "debug").output
    assert "restart" in lda("config", "set", "logging.console_format", "json").output
    monkeypatch.setenv("LDA_LOGGING__LEVEL", "ERROR")
    assert "no effect yet" in lda("config", "set", "logging.level", "INFO").output


def test_a_secret_cannot_be_saved_as_a_setting(isolated_home: Path) -> None:
    key = FAKE_SECRETS["openai"]
    output = lda("config", "set", "LDA_OPENAI_API_KEY", key, expect=1).output
    assert ".env" in output and key not in output
    everything = [path for path in isolated_home.rglob("*") if path.is_file()]
    assert everything and not any(key.encode() in path.read_bytes() for path in everything)


def test_runs_can_be_listed_and_shown() -> None:
    lda("doctor")
    lda("config", "set", "logging.level", "loud", expect=1)
    output = lda("runs", "list").output
    assert "cli doctor" in output and "cli config.set" in output
    assert "runs.list" not in output  # Not the command itself
    failed = lda("runs", "list", "--failed").output
    assert "config.set" in failed and "doctor" not in failed

    run_id = next(word for word in failed.split() if word.startswith("run_"))
    shown = lda("runs", "show", run_id).output
    assert "invalid_settings" in shown and "Result" in shown
    assert "loud" not in shown


def test_a_run_shows_its_cost_its_parent_and_what_it_started() -> None:
    lda("init")
    folder = data_folder() / "observability"
    observability.configure(folder)
    with (
        observability.run("request", "chat") as parent,
        observability.run("agent", "planner") as child,
    ):
        child.record("llm.call", cost=Cost(Decimal("0.0031")), measures={"tokens": 1200})
    [child_file] = folder.rglob(f"{child.id}.jsonl")
    with child_file.open("a") as file:
        file.write('{"half a li')

    assert child.id in lda("runs", "show", parent.id).output
    shown = lda("runs", "show", child.id).output
    assert "0.0031 USD" in shown and "tokens=1200" in shown and parent.id in shown
    assert "1 lines could not be read" in shown
    assert "0.0031 USD" in lda("runs", "list").output


def test_ctrl_c_stops_the_app_calmly(monkeypatch: pytest.MonkeyPatch) -> None:
    def ctrl_c(*_: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr("lda.settings.manager.SettingsManager.start", ctrl_c)
    assert "Traceback" not in lda("run").output
    [run] = list_runs(data_folder() / "observability")
    assert run.status == "cancelled"


def test_an_unknown_run_is_explained() -> None:
    lda("runs", "show", "../../.env", expect=1)
    lda("runs", "show", "run_20260316T090000Z_0123456789abcdef", expect=1)


def test_an_unexpected_error_is_logged_but_not_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = FAKE_SECRETS["anthropic"]

    def broken(*_: object) -> None:
        raise RuntimeError(f"unexpected {secret}")

    monkeypatch.setattr(cli, "save_settings", broken)
    output = lda("config", "set", "logging.level", "DEBUG", expect=3).output
    assert "lda runs show run_" in output
    [log_file] = (data_folder() / "logs").glob("*.jsonl")
    logged = log_file.read_text(encoding="utf-8")
    assert "RuntimeError" in logged and "unexpected" in logged
    assert secret not in logged + output


def test_old_logs_and_runs_are_deleted_at_the_start() -> None:
    lda("init")
    old_day = data_folder() / "observability" / "2020-01-01"
    old_day.mkdir()
    old_log = data_folder() / "logs" / "lda-20200101T000000Z-1-1.jsonl"
    old_log.parent.mkdir(exist_ok=True)
    old_log.write_text("")
    os.utime(old_log, (0, 0))
    lda("doctor")
    assert not old_day.exists() and not old_log.exists()


def test_the_readme_lists_every_setting() -> None:
    readme = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
    missing = [name for name in SETTINGS if f"`{name}`" not in readme]
    assert not missing


# --- Real programs ------------------------------------------------------------------------


def test_a_console_that_cannot_show_a_character() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "lda", "config", "set", "नमस्ते", "x"],
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
        timeout=60,
    )
    assert result.returncode == 1
    assert b"Traceback" not in result.stderr and b"\\u0928" in result.stderr


def test_programs_that_save_at_the_same_time_lose_nothing() -> None:
    changes = {
        "logging.level": "DEBUG",
        "user.locale": "hi-IN",
        "assistant.tone": "friendly",
        "assistant.persona": "tutor",
        "notifications.digest": "weekly",
        "limits.max_message_chars": "5000",
    }
    processes = [
        subprocess.Popen(
            [sys.executable, "-m", "lda", "config", "set", name, value],
            stdout=subprocess.DEVNULL,
        )
        for name, value in changes.items()
    ]
    assert [process.wait(timeout=60) for process in processes] == [0] * len(changes)
    settings = load_settings().settings
    assert {name: str(value_of(settings, name)) for name in changes} == changes


def test_a_running_app_uses_a_change_made_by_another_program() -> None:
    """The main promise of M1, tried with a real second process that is then killed."""
    lda("init")
    folder = data_folder() / "observability"

    def names() -> list[str]:
        return [entry["name"] for run in list_runs(folder) for entry in run.entries]

    process = subprocess.Popen(
        [sys.executable, "-m", "lda", "run"], stderr=subprocess.PIPE, encoding="utf-8"
    )
    try:
        wait_until(lambda: "run" in names())
        lda("config", "set", "logging.level", "DEBUG")
        wait_until(lambda: "settings.applied" in names())
    finally:
        process.kill()
        _, screen = process.communicate(timeout=30)
    assert "Settings changed: logging.level" in screen

    [killed] = [run for run in list_runs(folder) if run.name == "run"]
    assert killed.status == "unfinished"
    assert "stopped before it ended" in lda("runs", "show", killed.id).output
