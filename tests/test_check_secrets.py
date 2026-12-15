"""The secret check must catch secrets, stay quiet otherwise and never print a secret."""

from __future__ import annotations

import getpass
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fake_secrets import BODY, FAKE_SECRETS

PROJECT = Path(__file__).parents[1]
SCRIPT = PROJECT / "scripts" / "check_secrets.py"
EMAIL = "someone" + "@example.com"


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8"
    )


def run_check(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def stage(repo: Path, name: str, content: str | bytes) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode() if isinstance(content, str) else content)
    assert run_git(repo, "add", "--force", "--", name).returncode == 0


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    folder = tmp_path / "repo"
    folder.mkdir()
    run_git(folder, "init", "-b", "main")
    run_git(folder, "config", "user.name", "Test")
    run_git(folder, "config", "user.email", EMAIL)
    return folder


@pytest.mark.parametrize("secret", FAKE_SECRETS.values(), ids=FAKE_SECRETS.keys())
def test_secret_is_found_but_never_printed(repo: Path, secret: str) -> None:
    stage(repo, "notes.txt", f"first line\n{secret}\n")
    result = run_check(repo)
    assert result.returncode == 1
    assert "notes.txt:2" in result.stderr
    assert secret not in result.stdout + result.stderr
    assert BODY[:16] not in result.stdout + result.stderr


def test_secret_in_a_utf16_file_is_found(repo: Path) -> None:
    stage(repo, "notes.txt", FAKE_SECRETS["openai"].encode("utf-16"))
    assert run_check(repo).returncode == 1


@pytest.mark.parametrize(
    "text", [f"contact {EMAIL}", rf"C:\Users\{getpass.getuser()}\file", ""], ids=repr
)
def test_personal_data_is_found(repo: Path, text: str) -> None:
    stage(repo, "notes.txt", text)
    result = run_check(repo)
    assert result.returncode == (1 if text else 0)
    assert EMAIL not in result.stderr


@pytest.mark.parametrize(
    "name",
    [".env", "config/.env.local", "data/lda.db", "my.pem", "complete-project-details/brief.pdf"],
)
def test_forbidden_file_is_found(repo: Path, name: str) -> None:
    stage(repo, name, "harmless")
    result = run_check(repo)
    assert result.returncode == 1
    assert name in result.stderr


def test_ordinary_files_pass(repo: Path) -> None:
    stage(repo, ".env.example", (PROJECT / ".env.example").read_bytes())
    stage(repo, "code.py", "token = read_token()\nmax_tokens = 4000\npassword = None\n")
    stage(repo, "नोट 📝.txt", "मीटिंग कल है")
    result = run_check(repo)
    assert (result.returncode, result.stderr) == (0, "")


def test_checks_the_staged_version_not_the_file_on_disk(repo: Path) -> None:
    stage(repo, "notes.txt", FAKE_SECRETS["openai"])
    (repo / "notes.txt").write_text("cleaned up, but not staged again")
    assert run_check(repo).returncode == 1


def test_removing_a_secret_is_allowed(repo: Path) -> None:
    stage(repo, "notes.txt", FAKE_SECRETS["openai"])
    run_git(repo, "commit", "-m", "mistake")
    run_git(repo, "rm", "notes.txt")
    assert run_check(repo).returncode == 0


def test_checking_everything_includes_new_files_but_not_ignored_ones(repo: Path) -> None:
    stage(repo, ".gitignore", "private.txt\n")
    stage(repo, "deleted.txt", "gone from disk")
    (repo / "deleted.txt").unlink()
    (repo / "private.txt").write_text(FAKE_SECRETS["openai"])
    assert run_check(repo, "--all").returncode == 0
    (repo / "new.txt").write_text(FAKE_SECRETS["openai"])
    result = run_check(repo, "--all")
    assert result.returncode == 1
    assert "new.txt:1" in result.stderr


@pytest.fixture
def repo_with_hook(repo: Path) -> Path:
    """A repository with our hook turned on and a stand-in for the project environment."""
    for folder in ("scripts", ".githooks"):
        shutil.copytree(PROJECT / folder, repo / folder, ignore=shutil.ignore_patterns("__*"))
    run_git(repo, "config", "core.hooksPath", ".githooks")
    return repo


@pytest.mark.skipif(sys.platform != "win32", reason="uses a Windows folder link")
def test_hook_stops_a_real_commit(repo_with_hook: Path) -> None:
    repo = repo_with_hook
    venv = Path(sys.prefix)
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(repo / ".venv"), str(venv)],
        check=True,
        capture_output=True,
    )
    try:
        stage(repo, "notes.txt", FAKE_SECRETS["openai"])
        result = run_git(repo, "commit", "-m", "has a secret")
        assert result.returncode != 0
        assert "notes.txt:1" in result.stderr
        assert run_git(repo, "log").returncode != 0, "a commit was made"

        stage(repo, "notes.txt", "nothing secret")
        assert run_git(repo, "commit", "-m", "clean").returncode == 0
    finally:
        os.rmdir(repo / ".venv")  # Removes the link only, never the real environment.


def test_hook_stops_the_commit_when_it_cannot_run_the_check(repo_with_hook: Path) -> None:
    stage(repo_with_hook, "notes.txt", "nothing secret")
    result = run_git(repo_with_hook, "commit", "-m", "no environment")
    assert result.returncode != 0
    assert "uv sync" in result.stderr


def test_this_project_is_clean() -> None:
    result = run_check(PROJECT, "--all")
    assert result.returncode == 0, result.stderr
