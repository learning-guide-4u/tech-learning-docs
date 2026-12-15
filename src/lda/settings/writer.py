"""Creates config.toml and .env, and saves changes to config.toml."""

from __future__ import annotations

import os
import secrets
from collections.abc import Mapping
from datetime import time
from pathlib import Path
from typing import Any

import tomlkit
from tomlkit.items import Item

from lda.files import FileError, one_at_a_time, write_atomically
from lda.settings.loader import (
    CONFIG_FILE,
    SettingsError,
    check,
    default_layer,
    load_settings,
    nest,
)
from lda.settings.model import GROUPS, SETTINGS, Settings, value_of
from lda.settings.secrets import API_TOKEN, PROVIDER_KEYS
from lda.settings.sources import Layer, read_config_text, read_text, report_unknown_name


def save_settings(home: Path, changes: Mapping[str, str]) -> dict[str, str]:
    """Check some changes and save them all together, or raise SettingsError and save nothing.

    Returns the changes that have no effect yet, because a stronger source also sets them:
    the name of the setting, and where the stronger value is.
    """
    defaults = default_layer(home).settings
    change = Layer("the value you gave")
    for name, value in changes.items():
        if name in SETTINGS:
            change.settings[name] = value
        else:
            report_unknown_name(change, name)
    stop_if_wrong(change, defaults)
    checked = Settings.model_validate(nest({**defaults, **change.settings}))

    path = home / CONFIG_FILE
    try:
        with one_at_a_time(home):
            write_changes(path, changes, checked, defaults)
    except OSError as error:
        raise FileError(
            f"Cannot save {path}: {error.strerror}.",
            hint="Check that it is not read-only or open in another program.",
        ) from None
    return hidden(path, changes)


def write_changes(
    path: Path, changes: Mapping[str, str], checked: Settings, defaults: Mapping[str, Any]
) -> None:
    while True:
        before = content_of(path)
        file = Layer(str(path))
        text = read_text(path, file) or ""
        if file.problems:
            raise SettingsError(file.problems)
        try:
            document = tomlkit.parse(text)
        except tomlkit.exceptions.ParseError:
            read_config_text(text, file)  # Explains the mistake in our own words
            raise SettingsError(file.problems) from None
        for name in changes:
            group, field = name.split(".")
            if group not in document:
                document[group] = tomlkit.table()
            document[group][field] = to_toml(value_of(checked, name))

        new_text = tomlkit.dumps(document)
        # Check the result as a whole, so that we never save a file the app would refuse.
        read_config_text(new_text, file)
        stop_if_wrong(file, defaults)

        # The lock does not stop a text editor. If the file has just changed, start again.
        if content_of(path) == before:
            write_atomically(path, new_text.encode())
            return


def stop_if_wrong(layer: Layer, defaults: Mapping[str, Any]) -> None:
    problems = check(layer, defaults)
    if problems:
        raise SettingsError(problems)


def content_of(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def hidden(path: Path, names: Mapping[str, str]) -> dict[str, str]:
    try:
        where = load_settings().where
    except SettingsError:
        return {}  # A mistake in another place. It is reported when the app starts.
    return {name: where[name] for name in names if where[name] != str(path)}


def to_toml(value: Any) -> Item:
    if isinstance(value, time):
        return tomlkit.item(f"{value:%H:%M}")
    if isinstance(value, Path):
        text = str(value)
        # Single quotes keep a Windows path readable: 'D:\data' rather than "D:\\data".
        return tomlkit.string(text, literal="'" not in text)
    item: Item = tomlkit.item(value)
    return item


def starter_config(home: Path) -> str:
    """A config.toml that lists every setting, with the default values commented out."""
    defaults = Settings.model_validate(nest(default_layer(home).settings))
    lines = [
        "# Settings for Local Desktop Agent.",
        "# To change one, remove the # in front of it. Most changes apply within two seconds.",
        "# Secrets do not belong here. They go in the .env file next to this one.",
    ]
    for group in Settings.model_fields:
        lines += ["", f"[{group}]"]
        for name, info in SETTINGS.items():
            if name.startswith(f"{group}."):
                restart = " Needs a restart." if info.applies == "restart" else ""
                value = to_toml(value_of(defaults, name)).as_string()
                lines.append(f"# {info.about}. Must be {info.must_be}.{restart}")
                lines.append(f"# {name.removeprefix(f'{group}.')} = {value}")
    assert len(GROUPS) == len(Settings.model_fields)
    return "\n".join(lines) + "\n"


def starter_env() -> str:
    """A .env with a new random API token, and empty places for the provider keys."""
    keys = "\n".join(f"{name}=" for name in PROVIDER_KEYS.values())
    return (
        "# Secrets for Local Desktop Agent. Do not share this file.\n\n"
        "# Protects the local API. Made for you; any value of 16 or more characters works.\n"
        f"{API_TOKEN}={secrets.token_urlsafe(32)}\n\n"
        "# Keys for LLM providers. Fill in only the ones you use.\n"
        f"{keys}\n"
    )


def create_if_missing(path: Path, text: str) -> bool:
    """Create a file that only this user can read. Never replaces one that exists."""
    try:
        # 0o600 protects the file on Linux and macOS. On Windows, the folder does that.
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with open(descriptor, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return True
