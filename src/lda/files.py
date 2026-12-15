"""Saving small files safely."""

from __future__ import annotations

import os
import secrets
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from lda.errors import LdaError

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

LOCK_FILE = "lda.lock"
LONGEST_WAIT = 200  # Attempts, 0.05 seconds apart: about ten seconds


class FileError(LdaError):
    code = "file"


def write_atomically(path: Path, content: bytes) -> None:
    """Replace a file in one step, so that nobody ever sees half of it.

    The new content goes to a temporary file first. If the computer stops at any point, the
    file holds either all of the old content or all of the new.
    """
    temporary = path.with_name(f"{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        with open(temporary, "wb") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())  # Wait until it is really on the disk
        _replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _replace(source: Path, target: Path) -> None:
    # Windows refuses while another program has the target open, usually for a moment only.
    for _ in range(20):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(source, target)


@contextmanager
def one_at_a_time(home: Path) -> Iterator[None]:
    """Let only one program at a time change the files in the home folder.

    Without this, two programs could read the same file, each make a change, and the second
    would remove the change of the first. If a program is killed, the system opens the lock.
    """
    try:
        home.mkdir(parents=True, exist_ok=True)
        file = open(home / LOCK_FILE, "a+b")  # noqa: SIM115
    except OSError as error:
        raise FileError(
            f"Cannot write to {home}: {error.strerror}.",
            hint="Check that it is a folder and that you may write to it.",
        ) from None
    with file:
        for _ in range(LONGEST_WAIT):
            if _try_to_lock(file.fileno()):
                break
            time.sleep(0.05)
        else:
            raise FileError(
                "Another program is changing the settings.", hint="Try again in a moment."
            )
        yield  # Closing the file opens the lock


def _try_to_lock(file_number: int) -> bool:
    try:
        if sys.platform == "win32":
            os.lseek(file_number, 0, os.SEEK_SET)
            msvcrt.locking(file_number, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(file_number, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True
