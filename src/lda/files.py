"""Saving small files safely."""

from __future__ import annotations

import os
import secrets
import time
from pathlib import Path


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
