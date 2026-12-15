"""Changing settings while the app is running, and saving them."""

from __future__ import annotations

import logging
import tomllib
from pathlib import Path

import pytest
from fake_secrets import FAKE_SECRETS, LOCAL_TOKEN, TOKEN_LINE
from seed_m1 import PROFILES

from lda import observability
from lda.files import FileError
from lda.observability.reader import list_runs
from lda.settings.loader import LoadedSettings, SettingsError, load_settings
from lda.settings.manager import Change, SettingsManager
from lda.settings.model import SETTINGS, value_of
from lda.settings.sources import Layer, read_config_text
from lda.settings.writer import create_if_missing, save_settings, starter_config, starter_env


@pytest.fixture
def config(isolated_home: Path) -> Path:
    return isolated_home / "config.toml"


def level(manager: SettingsManager) -> str:
    return manager.current.settings.logging.level


# --- Changes while running ----------------------------------------------------------------


def test_a_change_applies_after_two_equal_looks(config: Path) -> None:
    manager = SettingsManager()
    changes: list[Change] = []
    manager.subscribe(lambda now, change: changes.append(change))
    config.write_text('[logging]\nlevel = "DEBUG"')

    assert manager.look() is None and level(manager) == "INFO"
    assert manager.look() == Change(applied=("logging.level",), waiting=())
    assert level(manager) == "DEBUG"
    assert manager.current.where["logging.level"] == str(config)
    assert manager.look() is None
    assert len(changes) == 1


def test_a_half_written_file_is_never_used(config: Path) -> None:
    config.write_text("[logging]\nretention_days = 60")
    manager = SettingsManager()
    config.write_text("")  # Some editors empty the file first. An empty file is valid.
    assert manager.look() is None
    config.write_text("[logging]\nretention_days = 90")
    assert manager.look() is None
    assert manager.current.settings.logging.retention_days == 60
    manager.look()
    assert manager.current.settings.logging.retention_days == 90


def test_deleting_the_file_brings_back_the_defaults(config: Path) -> None:
    config.write_text('[logging]\nlevel = "DEBUG"')
    manager = SettingsManager()
    config.unlink()
    manager.look()
    manager.look()
    assert level(manager) == "INFO"


def test_a_mistake_changes_nothing_and_is_explained(
    config: Path, caplog: pytest.LogCaptureFixture
) -> None:
    manager = SettingsManager()
    before = manager.current
    config.write_text('[logging]\nlevel = "DEBUG"\nretention_days = "many"')
    manager.look()
    assert manager.look() is None
    assert manager.current is before  # Not even the correct half of it
    assert manager.problem is not None and "logging.retention_days" in manager.problem.explain()
    assert "logging.retention_days" in caplog.text

    config.write_text('[logging]\nlevel = "DEBUG"')
    manager.look()
    manager.look()
    assert manager.problem is None and level(manager) == "DEBUG"


def test_a_restart_setting_waits(config: Path, tmp_path: Path) -> None:
    manager = SettingsManager()
    old = manager.current.settings.storage.data_dir
    config.write_text(f"[storage]\ndata_dir = '{tmp_path}'\n[logging]\nlevel = \"DEBUG\"")
    manager.look()
    change = manager.look()
    assert change == Change(applied=("logging.level",), waiting=("storage.data_dir",))
    assert manager.current.settings.storage.data_dir == old
    assert manager.current.where["storage.data_dir"] == "default"


def test_a_stronger_source_still_wins(config: Path) -> None:
    manager = SettingsManager(["logging.level=ERROR"])
    config.write_text('[logging]\nlevel = "DEBUG"')
    manager.look()
    assert manager.look() is None
    assert level(manager) == "ERROR"


def test_a_file_in_use_is_tried_again(config: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    manager = SettingsManager()
    config.write_text('[logging]\nlevel = "DEBUG"')

    def in_use(_: Path) -> bytes:
        raise PermissionError(13, "in use")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", in_use)
        assert manager.look() is None
    manager.look()
    manager.look()
    assert level(manager) == "DEBUG"


def test_one_failing_part_does_not_stop_the_others(
    config: Path, caplog: pytest.LogCaptureFixture
) -> None:
    manager = SettingsManager()
    told = []

    def broken(now: LoadedSettings, change: Change) -> None:
        raise RuntimeError

    manager.subscribe(broken)
    manager.subscribe(lambda now, change: told.append(change.applied))
    config.write_text('[logging]\nlevel = "DEBUG"')
    manager.look()
    manager.look()
    assert told == [("logging.level",)]
    assert "could not react" in caplog.text


def test_changes_are_recorded_by_name_only(config: Path, tmp_path: Path) -> None:
    folder = tmp_path / "observability"
    observability.configure(folder)
    manager = SettingsManager()
    config.write_text('[user]\ntimezone = "Asia/Singapore"')
    manager.look()
    manager.look()
    config.write_text('[user]\ntimezone = "Mars"')
    manager.look()
    manager.look()

    refused, applied = list_runs(folder)
    if applied.entries[1]["name"] != "settings.applied":  # Both started in the same second
        refused, applied = applied, refused
    assert applied.entries[1]["attrs"] == {"settings": ["user.timezone"], "waiting": []}
    assert refused.entries[1]["error"] == {"code": "invalid_settings", "type": "SettingsError"}
    assert not any("Singapore" in p.read_text() for p in folder.rglob("*.jsonl"))


# --- Saving -------------------------------------------------------------------------------


def test_saving_keeps_comments_and_other_settings(isolated_home: Path, config: Path) -> None:
    config.write_text('# mine\n[logging]\nlevel = "INFO"  # why\n\n[user]\nlocale = "hi-IN"\n')
    assert (
        save_settings(isolated_home, {"logging.level": "debug", "user.work_start": "08:30"}) == {}
    )
    text = config.read_text()
    assert "# mine" in text and "# why" in text
    assert tomllib.loads(text) == {
        "logging": {"level": "DEBUG"},
        "user": {"locale": "hi-IN", "work_start": "08:30"},
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"logging.level": "DEBUG", "logging.retention_days": "many"},
        {"logging.level": "DEBUG", "logging.colour": "red"},
        {"LDA_OPENAI_API_KEY": FAKE_SECRETS["openai"]},
    ],
)
def test_if_one_change_is_wrong_nothing_is_saved(
    isolated_home: Path, config: Path, changes: dict[str, str]
) -> None:
    with pytest.raises(SettingsError) as caught:
        save_settings(isolated_home, changes)
    assert "FAKE0123456789" not in caught.value.explain()
    assert not config.exists()


def test_a_broken_file_is_not_replaced(isolated_home: Path, config: Path) -> None:
    config.write_text("[logging\nlevel = ")
    with pytest.raises(SettingsError, match="1 problem"):
        save_settings(isolated_home, {"logging.level": "DEBUG"})
    assert config.read_text() == "[logging\nlevel = "


def test_an_earlier_mistake_in_the_file_is_reported_not_kept(
    isolated_home: Path, config: Path
) -> None:
    config.write_text('[user]\ntimezone = "Mars"\n')
    with pytest.raises(SettingsError) as caught:
        save_settings(isolated_home, {"logging.level": "DEBUG"})
    assert "user.timezone" in caught.value.explain()
    assert config.read_text() == '[user]\ntimezone = "Mars"\n'
    save_settings(isolated_home, {"user.timezone": "Asia/Kolkata"})  # It can be corrected


def test_a_windows_path_stays_readable(isolated_home: Path, config: Path, tmp_path: Path) -> None:
    save_settings(isolated_home, {"storage.data_dir": str(tmp_path)})
    assert f"data_dir = '{tmp_path}'" in config.read_text()
    with_quote = tmp_path / "priya's data"
    save_settings(isolated_home, {"storage.data_dir": str(with_quote)})
    assert load_settings().settings.storage.data_dir == with_quote


def test_a_change_made_by_someone_else_at_the_same_time_is_kept(
    isolated_home: Path, config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checks: list[int] = []

    def someone_saves_first(text: str, layer: Layer) -> None:
        read_config_text(text, layer)
        if not checks:
            config.write_text('[user]\nlocale = "hi-IN"\n')
        checks.append(1)

    monkeypatch.setattr("lda.settings.writer.read_config_text", someone_saves_first)
    save_settings(isolated_home, {"logging.level": "DEBUG"})
    assert tomllib.loads(config.read_text()) == {
        "user": {"locale": "hi-IN"},
        "logging": {"level": "DEBUG"},
    }


def test_a_hidden_change_is_reported(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LDA_LOGGING__LEVEL", "ERROR")
    hidden = save_settings(isolated_home, {"logging.level": "DEBUG", "user.locale": "hi-IN"})
    assert list(hidden) == ["logging.level"]
    assert hidden["logging.level"] == "environment variables"


@pytest.mark.parametrize("profile", PROFILES.values(), ids=PROFILES)
def test_profiles_from_the_seed_data_can_be_saved(
    isolated_home: Path, profile: dict[str, str]
) -> None:
    save_settings(isolated_home, profile)
    settings = load_settings().settings
    for name, value in profile.items():
        actual = value_of(settings, name)
        shown = f"{actual:%H:%M}" if hasattr(actual, "hour") else str(actual)
        assert shown.lower() == value


# --- The files made by "lda init" ---------------------------------------------------------


def test_the_starter_config_shows_every_setting_and_changes_nothing(
    isolated_home: Path, config: Path
) -> None:
    before = load_settings().settings
    config.write_text(starter_config(isolated_home), encoding="utf-8")
    assert load_settings().settings == before

    # Remove the # from every setting: the file must still be valid and mean the same.
    fields = {name.split(".")[1] for name in SETTINGS}
    text = "\n".join(
        line.removeprefix("# ") if line[2:].split(" = ")[0] in fields else line
        for line in config.read_text(encoding="utf-8").splitlines()
    )
    config.write_text(text, encoding="utf-8")
    loaded = load_settings()
    assert loaded.settings == before
    assert {loaded.where[name] for name in SETTINGS} == {str(config)}


def test_the_starter_env_has_a_new_token_each_time(isolated_home: Path) -> None:
    first, second = starter_env(), starter_env()
    assert first != second
    (isolated_home / ".env").write_text(first)
    secrets = load_settings().secrets
    assert secrets.is_set("LDA_API_TOKEN") and not secrets.is_set("LDA_OPENAI_API_KEY")


def test_files_that_exist_are_never_replaced(isolated_home: Path) -> None:
    path = isolated_home / ".env"
    path.write_text(TOKEN_LINE + LOCAL_TOKEN)
    assert not create_if_missing(path, "new")
    assert path.read_text() == TOKEN_LINE + LOCAL_TOKEN


def test_a_failed_save_is_not_hidden(
    isolated_home: Path, config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config.write_text("# mine")

    def always_in_use(*_: object) -> None:
        raise PermissionError(13, "in use")

    monkeypatch.setattr("lda.files.os.replace", always_in_use)
    monkeypatch.setattr("lda.files.time.sleep", lambda _: None)
    with pytest.raises(FileError, match="Cannot save .*in use"):
        save_settings(isolated_home, {"logging.level": "DEBUG"})
    assert config.read_text() == "# mine"


def test_the_watcher_survives_an_unexpected_error(
    config: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr("lda.settings.manager.SECONDS_BETWEEN_LOOKS", 0.01)
    manager = SettingsManager()
    real_look, looks = manager.look, []

    def fails_once() -> Change | None:
        looks.append(1)
        if len(looks) == 1:
            raise RuntimeError
        if len(looks) == 4:
            manager._stop.set()
        return real_look()

    monkeypatch.setattr(manager, "look", fails_once)
    config.write_text('[logging]\nlevel = "DEBUG"')
    manager.start()
    assert manager._thread is not None
    manager._thread.join(timeout=10)
    manager.stop()
    assert level(manager) == "DEBUG"
    assert any(record.levelno == logging.ERROR for record in caplog.records)
