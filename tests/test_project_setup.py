"""Checks that the project can be set up the same way on every computer."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import lda

PROJECT = Path(__file__).parents[1]
PYPROJECT = tomllib.loads((PROJECT / "pyproject.toml").read_text(encoding="utf-8"))


def is_ignored(path: str) -> bool:
    result = subprocess.run(["git", "check-ignore", "--quiet", path], cwd=PROJECT)
    return result.returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        ".env.local",
        "data/anything.json",
        "logs/today.jsonl",
        ".lda-dev/config.toml",
        "lda.db",
        ".venv/pyvenv.cfg",
        "complete-project-details/brief.pdf",
    ],
)
def test_private_and_local_files_are_ignored(path: str) -> None:
    assert is_ignored(path)


@pytest.mark.parametrize(
    "path", [".env.example", "uv.lock", "src/lda/logs.py", "src/lda/data/x.py", "docs/STATUS.md"]
)
def test_project_files_are_not_ignored(path: str) -> None:
    assert not is_ignored(path)


def test_python_version_is_the_same_everywhere() -> None:
    wanted = (PROJECT / ".python-version").read_text().strip()
    assert ".".join(map(str, sys.version_info[:3])) == wanted
    assert PYPROJECT["project"]["requires-python"].startswith(f">={wanted},")


def test_app_version_matches_the_package() -> None:
    assert lda.__version__ == PYPROJECT["project"]["version"]


def test_every_package_version_is_exact() -> None:
    listed = PYPROJECT["project"]["dependencies"] + PYPROJECT["dependency-groups"]["dev"]
    assert [item for item in listed if "==" not in item] == []
    assert (PROJECT / "uv.lock").is_file()


def test_env_example_has_names_but_no_values() -> None:
    lines = (PROJECT / ".env.example").read_text(encoding="utf-8").splitlines()
    entries = [line for line in lines if line and not line.startswith("#")]
    assert entries
    assert all(line.startswith("LDA_") and line.endswith("=") for line in entries)
