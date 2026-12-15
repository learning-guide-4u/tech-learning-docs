"""Settings: which source wins, and whether mistakes are explained clearly and safely."""

from __future__ import annotations

import json
import sys
from datetime import time
from pathlib import Path

import pytest
from fake_secrets import FAKE_SECRETS, TOKEN_LINE
from fake_secrets import LOCAL_TOKEN as TOKEN
from pydantic import ValidationError

from lda.errors import LdaError
from lda.redaction import hide_secrets
from lda.settings import MissingKeyError, SettingsError, load_settings, loader
from lda.settings.model import GROUPS, SETTINGS, value_of
from lda.settings.secrets import SECRET_NAMES
from lda.settings.sources import VARIABLES

PROJECT = Path(__file__).parents[1]
KEY = FAKE_SECRETS["openai"]
windows_only = pytest.mark.skipif(sys.platform != "win32", reason="about Windows paths")


class Computer:
    """Helps a test write settings the way a user would."""

    def __init__(self, home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.home = home
        self.monkeypatch = monkeypatch

    def config(self, text: str, encoding: str = "utf-8") -> None:
        (self.home / "config.toml").write_bytes(text.encode(encoding))

    def env_file(self, text: str) -> None:
        (self.home / ".env").write_text(text, encoding="utf-8")

    def variable(self, name: str, value: str) -> None:
        self.monkeypatch.setenv(name, value)

    def mistakes(self, *overrides: str) -> str:
        """Load settings that must be wrong, and return what the user would see."""
        with pytest.raises(SettingsError) as caught:
            load_settings(overrides)
        # The original error holds the bad value, so it must not travel along in a traceback.
        assert caught.value.__cause__ is None and caught.value.__context__ is None
        return caught.value.explain()


@pytest.fixture
def computer(isolated_home: Path, monkeypatch: pytest.MonkeyPatch) -> Computer:
    return Computer(isolated_home, monkeypatch)


# --- Defaults and priority ----------------------------------------------------------------


def test_works_with_no_settings_at_all(computer: Computer) -> None:
    loaded = load_settings()
    assert loaded.settings.logging.level == "INFO"
    assert loaded.settings.storage.data_dir == computer.home / "data"
    assert loaded.settings.user.timezone
    assert set(loaded.where.values()) == {"default"}


def test_each_source_beats_the_one_below_it(computer: Computer) -> None:
    def days() -> tuple[int, str]:
        loaded = load_settings(overrides)
        return loaded.settings.logging.retention_days, loaded.where["logging.retention_days"]

    overrides: list[str] = []
    assert days() == (30, "default")
    computer.config("[logging]\nretention_days = 1")
    assert days() == (1, str(computer.home / "config.toml"))
    computer.env_file("LDA_LOGGING__RETENTION_DAYS=2")
    assert days() == (2, str(computer.home / ".env"))
    computer.variable("LDA_LOGGING__RETENTION_DAYS", "3")
    assert days() == (3, "environment variables")
    overrides.append("logging.retention_days=4")
    assert days() == (4, "--set")


def test_sources_are_combined_setting_by_setting(computer: Computer) -> None:
    computer.config('[logging]\nlevel = "ERROR"\nretention_days = 5')
    computer.variable("LDA_LOGGING__LEVEL", "DEBUG")
    logging = load_settings().settings.logging
    assert (logging.level, logging.retention_days) == ("DEBUG", 5)


def test_empty_variable_means_not_set(computer: Computer) -> None:
    computer.env_file("LDA_API_TOKEN=\nLDA_LOGGING__LEVEL=\n")
    computer.variable("LDA_LOGGING__RETENTION_DAYS", "")
    loaded = load_settings()
    assert loaded.settings.logging.level == "INFO"
    assert not loaded.secrets.is_set("LDA_API_TOKEN")


def test_every_kind_of_value_can_be_set(computer: Computer) -> None:
    computer.config(
        "[user]\ntimezone = 'Europe/London'\nlocale = 'hi-IN'\nwork_start = '22:00'\n"
        "work_end = 06:00:00\n[limits]\nmax_message_chars = 5_000\n"
        "[logging]\nconsole_format = 'json'\n[observability]\nretention_days = 7\n"
    )
    settings = load_settings().settings
    assert settings.user.timezone == "Europe/London"
    assert (settings.user.work_start, settings.user.work_end) == (time(22), time(6))
    assert settings.limits.max_message_chars == 5000
    assert settings.logging.console_format == "json"
    assert settings.observability.retention_days == 7


def test_capital_letters_do_not_matter_in_choices(computer: Computer) -> None:
    computer.config("[logging]\nlevel = 'debug'\n[user]\ntimezone = 'asia/kolkata'")
    settings = load_settings().settings
    assert (settings.logging.level, settings.user.timezone) == ("DEBUG", "Asia/Kolkata")


def test_settings_cannot_be_changed_by_accident() -> None:
    settings = load_settings().settings
    with pytest.raises(ValidationError):
        settings.logging.level = "DEBUG"  # type: ignore[misc]


# --- Mistakes in names --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("config", "expected"),
    [
        ("[logging]\nlevl = 'INFO'", 'Did you mean "logging.level"?'),
        ("level = 'INFO'", 'Did you mean "logging.level"?'),
        ("[loging]\nlevel = 'INFO'", 'Did you mean "logging.level"?'),
        ("[usr]", "Did you mean [user]?"),
        ("logging = 'INFO'", "Write [logging]."),
        ("[logging.level]\nx = 1", '"logging.level.x" is not a setting'),
        ("[banana]\npeel = 1", '"banana.peel" is not a setting'),
        ("'logging.level' = 'INFO'\n[logging]\nlevel = 'INFO'", "set more than once"),
    ],
)
def test_wrong_name_in_the_file(computer: Computer, config: str, expected: str) -> None:
    computer.config(config)
    text = computer.mistakes()
    assert text.startswith("1 problem in your settings.")
    assert expected in text
    assert str(computer.home / "config.toml") in text


def test_wrong_name_in_the_environment(computer: Computer) -> None:
    computer.variable("LDA_LOGGING__LEVL", "INFO")
    assert "Did you mean LDA_LOGGING__LEVEL?" in computer.mistakes()


def test_other_programs_variables_are_ignored(computer: Computer) -> None:
    computer.variable("OPENAI_API_KEY", KEY)
    assert not load_settings().secrets.is_set("LDA_OPENAI_API_KEY")


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("LDA_OPNAI_API_KEY=x", "Did you mean LDA_OPENAI_API_KEY?"),
        ("OPENAI_API_KEY=x", "Did you mean LDA_OPENAI_API_KEY?"),
        ("just some words", "not in the form NAME=value"),
        ("LDA_API_TOKEN", "not in the form NAME=value"),
        ("LDA_HOME=C:/x", "cannot be set here"),
        ("LDA_LOGGING__LEVEL=INFO\nLDA_LOGGING__LEVEL=INFO", "set more than once"),
    ],
)
def test_wrong_line_in_the_env_file(computer: Computer, line: str, expected: str) -> None:
    computer.env_file(f"# a comment\n\n{line}\n")
    text = computer.mistakes()
    assert expected in text
    assert f".env, line {3 + line.count(chr(10))}" in text


# --- Mistakes in values -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("logging.level", "'verbose'"),
        ("logging.level", "5"),
        ("logging.retention_days", "0"),
        ("logging.retention_days", "3651"),
        ("logging.retention_days", "true"),
        ("logging.retention_days", "2.5"),
        ("logging.retention_days", "'many'"),
        ("logging.retention_days", "[1]"),
        ("limits.max_message_chars", "999"),
        ("limits.max_message_chars", "10_000_001"),
        ("user.timezone", "'IST5'"),
        ("user.timezone", "'../../x'"),
        ("user.locale", "'english'"),
        ("user.locale", "'en_IN'"),
        ("user.work_start", "'24:00'"),
        ("user.work_start", "'9am'"),
        ("user.work_start", "900"),
    ],
)
def test_wrong_value_says_what_is_allowed(computer: Computer, name: str, value: str) -> None:
    group, field = name.split(".")
    computer.config(f"[{group}]\n{field} = {value}")
    assert f'"{name}" must be {SETTINGS[name].must_be}.' in computer.mistakes()


@pytest.mark.parametrize(
    ("override", "suggestion"),
    [("logging.level=DEBG", "DEBUG"), ("user.timezone=Asia/Kolkatta", "Asia/Kolkata")],
)
def test_close_value_gets_a_suggestion(computer: Computer, override: str, suggestion: str) -> None:
    assert f'Did you mean "{suggestion}"?' in computer.mistakes(override)


def test_limits_of_a_range_are_allowed(computer: Computer) -> None:
    for days in (1, 3650):
        loaded = load_settings([f"logging.retention_days={days}"])
        assert loaded.settings.logging.retention_days == days


def test_all_mistakes_are_reported_together(computer: Computer) -> None:
    computer.config("[logging]\nlevl = 'x'\nretention_days = 0")
    computer.env_file("oops")
    computer.variable("LDA_USER__LOCALE", "x")
    text = computer.mistakes("nonsense")
    assert text.startswith("5 problems in your settings.")


def test_mistake_is_reported_even_when_a_higher_source_hides_it(computer: Computer) -> None:
    computer.config("[logging]\nlevel = 'wrong'")
    computer.variable("LDA_LOGGING__LEVEL", "INFO")
    assert "config.toml" in computer.mistakes()


# --- Files saved in unusual ways ----------------------------------------------------------


def test_file_saved_by_notepad_works(computer: Computer) -> None:
    computer.config("[logging]\r\nlevel = 'ERROR'\r\n", encoding="utf-8-sig")
    assert load_settings().settings.logging.level == "ERROR"


@pytest.mark.parametrize("encoding", ["utf-16", "cp1252"])
def test_wrong_encoding_is_explained(computer: Computer, encoding: str) -> None:
    computer.config("# café\n", encoding=encoding)
    assert "choose the encoding UTF-8" in computer.mistakes()


def test_broken_toml_says_where(computer: Computer) -> None:
    computer.config("[logging\nlevel = 'INFO'")
    text = computer.mistakes()
    assert "not valid TOML" in text and "line 1" in text


def test_settings_file_that_is_a_folder(computer: Computer) -> None:
    (computer.home / "config.toml").mkdir()
    assert "cannot be opened" in computer.mistakes()


# --- The data folder ----------------------------------------------------------------------


@windows_only
def test_good_folder_paths(computer: Computer) -> None:
    computer.variable("MY_PLACE", r"D:\place")
    for written, expected in {
        r"'D:\new data\नोट'": r"D:\new data\नोट",
        '"D:/with/slashes"': r"D:\with\slashes",
        r"'%MY_PLACE%\lda'": r"D:\place\lda",
        r"'~\lda'": str(Path.home() / "lda"),
        r"'D:\a\..\b'": r"D:\b",
    }.items():
        computer.config(f"[storage]\ndata_dir = {written}")
        assert str(load_settings().settings.storage.data_dir) == expected


@windows_only
@pytest.mark.parametrize(
    ("written", "expected"),
    [
        (r'"D:\new"', "Use single quotes"),  # \n silently becomes a new line
        (r'"D:\data"', "Windows paths in single quotes"),  # \d is not valid TOML at all
        (r"'data'", "Start from the drive"),
        (r"'\data'", "Start from the drive"),
        (r"'D:data'", "Start from the drive"),
        (r"'%NO_SUCH_NAME%\lda'", "does not exist on this computer"),
        (r"'D:\what?'", "Windows does not allow"),
        ("''", "must be a full folder path"),
        ("5", "must be a full folder path"),
    ],
)
def test_bad_folder_paths(computer: Computer, written: str, expected: str) -> None:
    computer.config(f"[storage]\ndata_dir = {written}")
    assert expected in computer.mistakes()


def test_home_must_be_a_full_path(computer: Computer) -> None:
    computer.variable("LDA_HOME", "somewhere")
    with pytest.raises(LdaError, match="full folder path"):
        load_settings()


def test_home_is_in_local_app_data_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LDA_HOME")
    home = load_settings().home
    assert home.name == "lda"
    assert home.is_relative_to(Path.home())  # The pretend user folder, from conftest.py


# --- Time zone detection ------------------------------------------------------------------


def test_unknown_computer_time_zone_becomes_utc(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> str:
        raise LookupError

    for detector in (fail, lambda: None, lambda: "Not/AZone"):
        monkeypatch.setattr(loader, "get_localzone_name", detector)
        assert load_settings().settings.user.timezone == "UTC"


# --- Secrets ------------------------------------------------------------------------------


def test_secret_can_be_used_but_not_printed(computer: Computer) -> None:
    computer.env_file(f"LDA_OPENAI_API_KEY={KEY}\nLDA_API_TOKEN={TOKEN}")
    loaded = load_settings()
    assert loaded.secrets.provider_key("openai").get_secret_value() == KEY
    assert loaded.secrets.api_token.get_secret_value() == TOKEN
    shown = f"{loaded} {loaded!r} {vars(loaded)} {loaded.settings.model_dump_json()}"
    assert KEY not in shown and TOKEN not in shown


def test_environment_secret_beats_env_file(computer: Computer) -> None:
    computer.env_file(f"LDA_API_TOKEN={TOKEN}")
    computer.variable("LDA_API_TOKEN", TOKEN + "-newer")
    loaded = load_settings()
    assert loaded.secrets.api_token.get_secret_value() == TOKEN + "-newer"
    assert loaded.where["LDA_API_TOKEN"] == "environment variables"


def test_dollar_sign_in_a_secret_is_kept(computer: Computer) -> None:
    value = "abc$HOME${USER}defghijk"
    computer.env_file(TOKEN_LINE + value)
    assert load_settings().secrets.api_token.get_secret_value() == value


def test_secrets_are_hidden_from_text_as_soon_as_they_are_loaded(computer: Computer) -> None:
    computer.env_file(f"LDA_API_TOKEN={TOKEN}")
    computer.config("[logging]\nlevel = 'wrong'")
    computer.mistakes()  # Loading failed, and the token must be hidden even so.
    assert TOKEN not in hide_secrets(f"the value is {TOKEN}")


def test_missing_key_is_clear_and_does_not_stop_the_app() -> None:
    loaded = load_settings()
    with pytest.raises(MissingKeyError) as caught:
        loaded.secrets.provider_key("openai")
    assert "Add LDA_OPENAI_API_KEY to the .env file" in caught.value.explain()


@pytest.mark.parametrize("name", ["api_token", "openai_api_key", "llm.apikey", "x.password"])
def test_secret_in_the_wrong_place_is_refused(computer: Computer, name: str) -> None:
    computer.config(f'{name} = "{KEY}"')
    for text in (computer.mistakes(), computer.mistakes(f"{name}={KEY}")):
        assert "secrets are not allowed here" in text
        assert KEY not in text


@pytest.mark.parametrize(
    "value",
    [
        "tiny-one",
        "has a space inside it",
        "“curly-quotes-from-word”",
        "zero-width\u200bspace-inside",
    ],
)
def test_badly_copied_secret_is_reported_without_showing_it(computer: Computer, value: str) -> None:
    computer.env_file(TOKEN_LINE + value)
    text = computer.mistakes()
    assert "LDA_API_TOKEN" in text
    assert value not in text


def test_key_pasted_into_any_wrong_place_is_never_shown(computer: Computer) -> None:
    # The second one has no shape that redaction could recognise, so this also proves that
    # error messages never contain the value in the first place.
    for secret in (KEY, "hunter2<plain>password"):
        for name in SETTINGS:
            assert secret not in computer.mistakes(f"{name}={secret}")
    assert KEY not in computer.mistakes(KEY)
    assert KEY not in computer.mistakes(f"{KEY}=x")
    computer.env_file(KEY)
    assert KEY not in computer.mistakes()
    computer.env_file(f"LDA_OPNAI_API_KEY={KEY}")
    assert KEY not in computer.mistakes()


# --- Rules every setting must follow ------------------------------------------------------


def test_every_setting_is_described() -> None:
    for info in SETTINGS.values():
        assert info.about and info.must_be, info.name
        assert info.applies in ("live", "restart")
        assert info.name.split(".")[0] in GROUPS


def test_settings_that_need_a_restart() -> None:
    # Changing this list is a decision. See the three-part rule in model.py.
    waiting = {info.name for info in SETTINGS.values() if info.applies == "restart"}
    assert waiting == {"storage.data_dir", "logging.console_format"}


def test_every_setting_can_come_from_every_source(computer: Computer) -> None:
    loaded = load_settings()
    for variable, name in VARIABLES.items():
        value = value_of(loaded.settings, name)
        text = value.strftime("%H:%M") if isinstance(value, time) else str(value)
        computer.config("[{}]\n{} = {}".format(*name.split("."), json.dumps(text)))
        computer.variable(variable, text)
        again = load_settings([f"{name}={text}"])
        assert value_of(again.settings, name) == value
        computer.monkeypatch.delenv(variable)


def test_env_example_lists_exactly_the_secrets_we_support() -> None:
    lines = (PROJECT / ".env.example").read_text(encoding="utf-8").splitlines()
    names = {line.rstrip("=") for line in lines if line and not line.startswith("#")}
    assert names == SECRET_NAMES
