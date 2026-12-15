"""Finds the data folder, and makes sure it is the right one.

Two small files work together:
    <data folder>/.lda-data.json   gives the folder an ID
    <home>/state.json              remembers which ID we expect

If the expected folder is missing, we stop. Creating an empty one in its place would look to
the user as if everything had been lost.
"""

from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from lda import clock
from lda.errors import LdaError
from lda.files import one_at_a_time, write_atomically

ID_FILE = ".lda-data.json"
STATE_FILE = "state.json"
LAYOUT = 1  # Increase when the way files are arranged in the data folder changes

CLOUD_FOLDERS = ("onedrive", "dropbox", "google drive", "googledrive", "iclouddrive")

# What to do when the folder is not the one we expect:
#   normal   stop and explain
#   adopt    use the data that is in the chosen folder
#   new      start again with an empty folder
Mode = Literal["normal", "adopt", "new"]


class DataFolderError(LdaError):
    code = "data_folder"


@dataclass(frozen=True)
class DataFolder:
    path: Path
    id: str
    warnings: tuple[str, ...] = ()

    @property
    def logs(self) -> Path:
        return self.path / "logs"

    @property
    def observability(self) -> Path:
        return self.path / "observability"


def open_data_folder(home: Path, path: Path, mode: Mode = "normal") -> DataFolder:
    """Return the data folder, creating it only when that is safe."""
    if home.is_relative_to(path):
        raise DataFolderError(
            f"{path} holds your settings and keys, so it cannot be the data folder.",
            hint="Set storage.data_dir to another folder, for example one inside it.",
        )
    with one_at_a_time(home):
        return find_or_create(home, path, mode)


def find_or_create(home: Path, path: Path, mode: Mode) -> DataFolder:
    state, state_is_damaged = read_json(home / STATE_FILE, needs="data_id")
    expected_id = state["data_id"] if state else None
    folder_id = read_id(path, mode)

    if folder_id is None:
        if (expected_id or state_is_damaged) and mode != "new":
            known_place = state.get("data_dir") if state else None
            moved = known_place and known_place != str(path)
            last_seen = f" It was last seen at {known_place}." if moved else ""
            raise DataFolderError(
                f"Your data was not found at {path}.{last_seen}",
                hint="Is the drive connected? If you moved the data, set storage.data_dir to its "
                "new place.\nTo start again with empty data, run: lda init --new-data",
            )
        folder_id = create(path)
    elif mode == "new":
        raise DataFolderError(
            f"{path} already holds data.", hint="Set storage.data_dir to an empty folder."
        )
    elif expected_id and folder_id != expected_id and mode != "adopt":
        raise DataFolderError(
            f"The data at {path} is not the data you used before.",
            hint="To use it anyway, run: lda init --use-existing",
        )

    check_writable(path)
    if not state or (expected_id, state.get("data_dir")) != (folder_id, str(path)):
        write_json(home / STATE_FILE, {"data_id": folder_id, "data_dir": str(path)})
    return DataFolder(path, folder_id, tuple(find_warnings(path)))


def read_id(path: Path, mode: Mode) -> str | None:
    """The ID of a data folder, or None if this is not one."""
    content, damaged = read_json(path / ID_FILE, needs="id")
    if damaged and mode == "adopt":
        return write_id(path)
    if damaged:
        raise DataFolderError(
            f"The file {ID_FILE} in {path} is damaged.",
            hint="Your other files are not affected. To repair it, run: lda init --use-existing",
        )
    if content is None:
        return None
    layout = content.get("layout")
    if isinstance(layout, int) and layout > LAYOUT:
        raise DataFolderError(
            f"The data at {path} was made by a newer version of this app.",
            hint="Update the app, then try again.",
        )
    return str(content["id"])


def create(path: Path) -> str:
    if not Path(path.anchor).exists():
        raise DataFolderError(
            f"There is no drive {path.anchor}", hint="Connect the drive or change storage.data_dir."
        )
    try:
        if path.exists() and any(path.iterdir()):
            raise DataFolderError(
                f"{path} already holds other files.",
                hint="Choose an empty folder, so that our files never mix with yours.",
            )
        path.mkdir(parents=True, exist_ok=True)
        return write_id(path)
    except OSError as error:
        raise cannot_write(path, error) from None


def write_id(path: Path) -> str:
    folder_id = secrets.token_hex(16)
    created_at = clock.to_text(clock.now())
    write_json(path / ID_FILE, {"id": folder_id, "layout": LAYOUT, "created_at": created_at})
    return folder_id


def check_writable(path: Path) -> None:
    test_file = path / f".write-test-{secrets.token_hex(4)}"
    try:
        test_file.write_bytes(b"")
        test_file.unlink()
    except OSError as error:
        raise cannot_write(path, error) from None


def cannot_write(path: Path, error: OSError) -> DataFolderError:
    return DataFolderError(
        f"Cannot write to {path}: {error.strerror}.",
        hint="Check that the disk is not full or read-only, or change storage.data_dir.",
    )


def find_warnings(path: Path) -> list[str]:
    """Reasons why the data might leave this computer."""
    warnings = []
    if any(part.casefold().startswith(CLOUD_FOLDERS) for part in path.parts):
        warnings.append(f"{path} seems to be copied to the cloud, so your data leaves this PC.")
    if is_network_path(path):
        warnings.append(f"{path} is on a network, so your data leaves this PC.")
    return warnings


def is_network_path(path: Path) -> bool:
    if str(path).startswith("\\\\"):
        return True
    if os.name != "nt":
        return False
    import ctypes

    network_drive = 4
    return bool(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == network_drive)


def read_json(path: Path, *, needs: str) -> tuple[dict[str, Any] | None, bool]:
    """The content, and whether the file exists but is damaged."""
    try:
        content = json.loads(path.read_bytes())
    except OSError:
        # Missing file, missing drive, or a drive that is not ready.
        return None, path.is_file()
    except ValueError:
        return None, True
    if isinstance(content, dict) and isinstance(content.get(needs), str):
        return content, False
    return None, True


def write_json(path: Path, content: dict[str, Any]) -> None:
    write_atomically(path, json.dumps(content, indent=2, ensure_ascii=False).encode())
