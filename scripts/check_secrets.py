"""Stop secrets and personal data from getting into Git.

    python scripts/check_secrets.py          check what is about to be committed
    python scripts/check_secrets.py --all    check every file in the project, including new ones

Uses only the standard library, so it works before any package is installed.
It reports where a problem is and what kind it is, but never prints the secret.
"""

from __future__ import annotations

import argparse
import getpass
import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

# Text that looks like a real credential.
SECRET_PATTERNS: dict[str, re.Pattern[str]] = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "OpenAI or Anthropic key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    "Google API key": re.compile(r"\bAIza[A-Za-z0-9_-]{30,}"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    "AWS access key": re.compile(r"\bAKIA[A-Z0-9]{16}\b"),
    # One of our own secrets with any value after the "=" on the same line.
    "value for an LDA secret": re.compile(
        r"\bLDA_(?:API_TOKEN|[A-Z0-9_]+_API_KEY)[ \t]*=[ \t]*[\"']?[A-Za-z0-9+/_.-]{8,}"
    ),
    # For example:  password = "a-long-value"
    "hard-coded password or token": re.compile(
        r"(?i)(?:api_?key|token|secret|password)[\"']?[ \t]*[:=]"
        r"[ \t]*[\"'][A-Za-z0-9+/=_.-]{16,}[\"']"
    ),
}

# Files that must never be committed, whatever they contain.
FORBIDDEN_NAMES = re.compile(r"(?i)^(?:\.env(?:\..+)?|.+\.(?:pem|pfx|key|db|sqlite3?))$")
ALLOWED_NAMES = {".env.example"}
FORBIDDEN_FOLDERS = {"complete-project-details"}


@dataclass(frozen=True)
class Problem:
    path: str
    line: int | None  # None means the file itself is the problem
    kind: str

    def __str__(self) -> str:
        where = self.path if self.line is None else f"{self.path}:{self.line}"
        return f"{where}  {self.kind}"


def git(*args: str, check: bool = True) -> bytes:
    return subprocess.run(["git", *args], check=check, capture_output=True).stdout


def personal_patterns() -> dict[str, re.Pattern[str]]:
    """Details of whoever is committing, looked up now so they are never written here."""
    patterns = {
        "your Windows user folder": re.compile(
            rf"(?i)[\\/]Users[\\/]+{re.escape(getpass.getuser())}\b"
        )
    }
    email = git("config", "user.email", check=False).decode("utf-8", "replace").strip()
    if email:
        patterns["your email address"] = re.compile(rf"(?i){re.escape(email)}")
    return patterns


def check_name(path: str) -> Problem | None:
    parts = PurePosixPath(path)
    if parts.parts[0] in FORBIDDEN_FOLDERS:
        return Problem(path, None, "folder must stay out of Git")
    if parts.name not in ALLOWED_NAMES and FORBIDDEN_NAMES.match(parts.name):
        return Problem(path, None, "this kind of file must stay out of Git")
    return None


def check_content(
    path: str, content: bytes, patterns: dict[str, re.Pattern[str]]
) -> Iterator[Problem]:
    # Windows tools sometimes save UTF-16, which puts a zero byte beside each letter and
    # would hide a key from the patterns. Dropping the zero bytes makes it readable again.
    text = content.replace(b"\0", b"").decode("utf-8", "replace")
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in patterns.items():
            if pattern.search(line):
                yield Problem(path, number, kind)


def files_to_check(everything: bool) -> list[str]:
    if everything:
        # Files Git tracks, plus new files that it does not ignore.
        output = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    else:
        # "d" leaves out deleted files: removing a secret must always be allowed.
        output = git("diff", "--cached", "--name-only", "--diff-filter=d", "-z")
    return [name.decode("utf-8", "surrogateescape") for name in output.split(b"\0") if name]


def find_problems(everything: bool) -> list[Problem]:
    patterns = SECRET_PATTERNS | personal_patterns()
    problems: list[Problem] = []
    for path in files_to_check(everything):
        bad_name = check_name(path)
        if bad_name:
            problems.append(bad_name)
            continue
        if everything:
            file = Path(path)
            content = file.read_bytes() if file.is_file() else b""  # It may be deleted
        else:
            # ":path" is the version Git would commit, which can differ from the file on disk.
            content = git("show", f":{path}")
        problems.extend(check_content(path, content, patterns))
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Look for secrets and personal data in Git.")
    parser.add_argument("--all", action="store_true", help="check every file in the project")
    everything = parser.parse_args().all

    # A file name may hold characters that the Windows console cannot show.
    sys.stderr.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]

    problems = find_problems(everything)
    if not problems:
        return 0

    print(f"Stopped: found {len(problems)} possible secret(s) or personal data.", file=sys.stderr)
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
    print(
        "Remove the value and try again. If it was a real key, replace it with a new one.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
