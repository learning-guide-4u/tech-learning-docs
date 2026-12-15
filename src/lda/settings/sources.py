"""Reads each place a setting can come from.

Every reader returns a Layer: the values it found, under standard names such as
"logging.level", plus any mistakes. Readers do not judge the values; the loader does that.
"""

from __future__ import annotations

import io
import os
import re
import tomllib
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv.parser import parse_stream

from lda.errors import LdaError
from lda.settings.model import GROUPS, SETTINGS
from lda.settings.secrets import SECRET_NAMES
from lda.text import closest

HOME_VARIABLE = "LDA_HOME"
PREFIX = "LDA_"
LOOKS_SECRET = re.compile(r"(?i)(?:(?:^|[._-])key|apikey|token|secret|password|passwd)$")

# "logging.level" is LDA_LOGGING__LEVEL in the environment.
VARIABLES = {PREFIX + name.upper().replace(".", "__"): name for name in SETTINGS}


@dataclass(frozen=True)
class Problem:
    what: str
    where: str
    fix: str | None = None


@dataclass
class Layer:
    where: str  # Shown to the user, for example the path of the file
    settings: dict[str, Any] = field(default_factory=dict)
    secrets: dict[str, str] = field(default_factory=dict)
    problems: list[Problem] = field(default_factory=list)

    def problem(self, what: str, fix: str | None = None, *, line: int | None = None) -> None:
        where = self.where if line is None else f"{self.where}, line {line}"
        self.problems.append(Problem(what, where, fix))


def home_folder() -> Path:
    """Where config.toml and .env live. LDA_HOME moves it, mainly for tests and developers."""
    chosen = os.environ.get(HOME_VARIABLE)
    if chosen:
        if not Path(chosen).is_absolute():
            raise LdaError(
                f"{HOME_VARIABLE} must be a full folder path.",
                hint=r"For example C:\lda-test.",
            )
        return Path(chosen)
    if os.name == "nt":
        # Local, not Roaming: company computers copy the Roaming folder to a server.
        return Path(os.environ["LOCALAPPDATA"]) / "lda"
    return Path.home() / ".local" / "share" / "lda"


# --- Reading a text file ------------------------------------------------------------------


def read_text(path: Path, layer: Layer) -> str | None:
    """The contents of a file, or None if there is no file or it cannot be read."""
    try:
        content = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError:
        layer.problem("This file cannot be opened.", "Check that it is a file you can read.")
        return None
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        layer.problem(
            "This file is saved as UTF-16, which is not supported.",
            "In Notepad, use Save as and choose the encoding UTF-8.",
        )
        return None
    try:
        return content.decode("utf-8-sig")  # Accepts the mark some Windows editors add
    except UnicodeDecodeError:
        layer.problem(
            "This file contains characters that are not UTF-8.",
            "In Notepad, use Save as and choose the encoding UTF-8.",
        )
        return None


# --- config.toml --------------------------------------------------------------------------


def read_config_file(path: Path) -> Layer:
    layer = Layer(str(path))
    text = read_text(path, layer)
    if text is not None:
        read_config_text(text, layer)
    return layer


def read_config_text(text: str, layer: Layer) -> None:
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        fix = None
        if "\\" in str(error):
            fix = r"Put Windows paths in single quotes, for example 'D:\data'."
        layer.problem(f"This file is not valid TOML: {error}.", fix)
        return

    for name, value in flatten(document):
        if name in layer.settings:
            layer.problem(f'"{name}" is set more than once.')
        elif name in SETTINGS:
            layer.settings[name] = value
        else:
            report_unknown_name(layer, name)


def flatten(document: Mapping[str, Any], prefix: str = "") -> Iterator[tuple[str, Any]]:
    """Turn {"logging": {"level": "INFO"}} into ("logging.level", "INFO")."""
    for key, value in document.items():
        name = prefix + key
        if not isinstance(value, dict):
            yield name, value
        elif value:
            yield from flatten(value, name + ".")
        elif name not in GROUPS:
            yield name, value  # An empty group with an unknown name is still a typo


def report_unknown_name(layer: Layer, name: str) -> None:
    if LOOKS_SECRET.search(name):
        layer.problem(
            f'"{name}" looks like a secret, and secrets are not allowed here.',
            "Put it in the .env file, using a name from .env.example.",
        )
    elif name in GROUPS:
        layer.problem(f'"{name}" is a group of settings, not a setting.', f"Write [{name}].")
    elif "." not in name and (group := closest(name, GROUPS)):
        layer.problem(f'"{name}" is not a group of settings.', f"Did you mean [{group}]?")
    else:
        layer.problem(f'"{name}" is not a setting.', suggest(name))


def suggest(name: str) -> str | None:
    match = closest(name, SETTINGS)
    if match is None:
        # Perhaps only the last part is right, such as "level" without "logging".
        last_parts = {setting.split(".")[1]: setting for setting in SETTINGS}
        last_part = closest(name.rpartition(".")[2], last_parts)
        match = last_parts[last_part] if last_part else None
    return f'Did you mean "{match}"?' if match else None


# --- .env and environment variables -------------------------------------------------------


def read_env_file(path: Path) -> Layer:
    layer = Layer(str(path))
    text = read_text(path, layer)
    if text is None:
        return layer
    seen = set()
    # We use the parser directly because dotenv's usual function skips broken lines.
    for item in parse_stream(io.StringIO(text)):
        line = item.original.line + leading_blank_lines(item.original.string)
        if item.error or (item.key is not None and item.value is None):
            layer.problem("This line is not in the form NAME=value.", line=line)
        elif item.key is not None and item.value is not None:
            name = item.key.upper()
            if name in seen:
                layer.problem(f"{name} is set more than once.", line=line)
            seen.add(name)
            add_variable(layer, name, item.value, line=line)
    return layer


def leading_blank_lines(text: str) -> int:
    return text[: len(text) - len(text.lstrip())].count("\n")


def read_environment(environment: Mapping[str, str]) -> Layer:
    layer = Layer("environment variables")
    for name, value in environment.items():
        name = name.upper()
        if name.startswith(PREFIX) and name != HOME_VARIABLE:
            add_variable(layer, name, value)
    return layer


def add_variable(layer: Layer, name: str, value: str, *, line: int | None = None) -> None:
    if name == HOME_VARIABLE:
        layer.problem(
            f"{HOME_VARIABLE} cannot be set here, because it decides where this file is.",
            "Set it as an environment variable.",
            line=line,
        )
    elif name not in VARIABLES and name not in SECRET_NAMES:
        match = closest(name, [*VARIABLES, *SECRET_NAMES])
        fix = f"Did you mean {match}?" if match else None
        layer.problem(f"{name} is not a setting.", fix, line=line)
    elif not value.strip():
        pass  # "NAME=" with nothing after it means "not set", as in .env.example
    elif name in SECRET_NAMES:
        layer.secrets[name] = value.strip()
    else:
        layer.settings[VARIABLES[name]] = value


# --- --set name=value ---------------------------------------------------------------------


def read_overrides(overrides: Iterable[str]) -> Layer:
    layer = Layer("--set")
    for override in overrides:
        name, equals, value = override.partition("=")
        name = name.strip()
        if not equals:
            layer.problem(
                "An override is not in the form name=value.",
                "For example: --set logging.level=DEBUG",
            )
        elif name in SETTINGS:
            layer.settings[name] = value
        else:
            report_unknown_name(layer, name)
    return layer
