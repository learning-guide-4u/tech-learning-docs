"""Saving files safely, and finding the right data folder."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from lda.files import FileError, one_at_a_time, write_atomically
from lda.storage import location
from lda.storage.location import ID_FILE, STATE_FILE, DataFolderError, open_data_folder


def test_a_file_is_replaced_completely(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("old, and much longer than the new content")
    write_atomically(path, b"new")
    assert path.read_bytes() == b"new"
    assert list(tmp_path.glob("*.tmp")) == []


def test_the_old_file_survives_a_failed_save(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "config.toml"
    path.write_text("old")

    def disk_full(_: int) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "fsync", disk_full)
    with pytest.raises(OSError, match="No space"):
        write_atomically(path, b"new")
    assert path.read_text() == "old"
    assert list(tmp_path.glob("*.tmp")) == []


def test_saving_waits_for_a_file_that_is_briefly_in_use(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_replace, attempts = os.replace, []

    def busy_twice(source: Path, target: Path) -> None:
        attempts.append(1)
        if len(attempts) < 3:
            raise PermissionError(13, "in use")
        real_replace(source, target)

    monkeypatch.setattr(os, "replace", busy_twice)
    monkeypatch.setattr("lda.files.time.sleep", lambda _: None)
    write_atomically(tmp_path / "file", b"new")
    assert (tmp_path / "file").read_bytes() == b"new"


def test_a_lock_that_is_never_opened_is_explained(
    isolated_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("lda.files.LONGEST_WAIT", 2)
    with (
        one_at_a_time(isolated_home),
        pytest.raises(FileError, match="Another program"),
        one_at_a_time(isolated_home),
    ):
        pytest.fail("Two at a time.")
    with one_at_a_time(isolated_home):
        pass  # Free again


@pytest.mark.parametrize("place", [".", ".."])
def test_the_data_folder_cannot_hold_the_keys(isolated_home: Path, place: str) -> None:
    with pytest.raises(DataFolderError, match="settings and keys"):
        open_data_folder(isolated_home, (isolated_home / place).resolve())


def test_the_first_start_creates_the_folder_and_later_ones_find_it(
    isolated_home: Path, tmp_path: Path
) -> None:
    path = tmp_path / "data"
    first = open_data_folder(isolated_home, path)
    assert open_data_folder(isolated_home, path) == first
    assert json.loads((path / ID_FILE).read_text())["id"] == first.id


def test_missing_data_is_never_replaced_by_an_empty_folder(
    isolated_home: Path, tmp_path: Path
) -> None:
    path = tmp_path / "data"
    open_data_folder(isolated_home, path)
    path.rename(tmp_path / "unplugged")

    with pytest.raises(DataFolderError, match="not found") as caught:
        open_data_folder(isolated_home, path)
    assert "storage.data_dir" in caught.value.explain()
    assert not path.exists()


def test_moved_data_is_found_after_changing_the_setting(
    isolated_home: Path, tmp_path: Path
) -> None:
    first = open_data_folder(isolated_home, tmp_path / "data")
    (tmp_path / "data").rename(tmp_path / "moved")
    assert open_data_folder(isolated_home, tmp_path / "moved").id == first.id


def test_other_data_is_used_only_when_asked(isolated_home: Path, tmp_path: Path) -> None:
    other = open_data_folder(tmp_path / "other-home", tmp_path / "other")
    open_data_folder(isolated_home, tmp_path / "mine")

    with pytest.raises(DataFolderError, match="not the data you used before"):
        open_data_folder(isolated_home, tmp_path / "other")
    assert open_data_folder(isolated_home, tmp_path / "other", "adopt").id == other.id
    assert open_data_folder(isolated_home, tmp_path / "other").id == other.id


def test_starting_again_needs_an_empty_folder(isolated_home: Path, tmp_path: Path) -> None:
    first = open_data_folder(isolated_home, tmp_path / "data")
    with pytest.raises(DataFolderError, match="already holds data"):
        open_data_folder(isolated_home, tmp_path / "data", "new")
    assert open_data_folder(isolated_home, tmp_path / "new", "new").id != first.id


def test_our_files_are_never_mixed_with_other_files(isolated_home: Path, tmp_path: Path) -> None:
    photos = tmp_path / "photos"
    photos.mkdir()
    (photos / "holiday.jpg").write_bytes(b"...")
    with pytest.raises(DataFolderError, match="already holds other files"):
        open_data_folder(isolated_home, photos)
    assert [file.name for file in photos.iterdir()] == ["holiday.jpg"]


def test_a_damaged_id_file_can_be_repaired(isolated_home: Path, tmp_path: Path) -> None:
    path = tmp_path / "data"
    open_data_folder(isolated_home, path)
    (path / ID_FILE).write_text('{"id": ')
    with pytest.raises(DataFolderError, match="damaged"):
        open_data_folder(isolated_home, path)
    repaired = open_data_folder(isolated_home, path, "adopt")
    assert open_data_folder(isolated_home, path) == repaired


@pytest.mark.parametrize("content", ["", "[]", "{}", '{"data_id": 5}'])
def test_a_damaged_state_file_does_not_lose_track_of_the_data(
    isolated_home: Path, tmp_path: Path, content: str
) -> None:
    first = open_data_folder(isolated_home, tmp_path / "data")
    (isolated_home / STATE_FILE).write_text(content)

    # The data is missing too: we cannot know that this is a first start, so we stop.
    with pytest.raises(DataFolderError, match="not found"):
        open_data_folder(isolated_home, tmp_path / "elsewhere")
    # The data is there: everything repairs itself.
    assert open_data_folder(isolated_home, tmp_path / "data").id == first.id
    assert json.loads((isolated_home / STATE_FILE).read_text())["data_id"] == first.id


def test_data_from_a_newer_app_is_left_alone(isolated_home: Path, tmp_path: Path) -> None:
    path = tmp_path / "data"
    open_data_folder(isolated_home, path)
    newer = json.dumps({"id": "abc", "layout": 99})
    (path / ID_FILE).write_text(newer)
    with pytest.raises(DataFolderError, match="newer version"):
        open_data_folder(isolated_home, path, "adopt")
    assert (path / ID_FILE).read_text() == newer


def test_a_folder_we_cannot_write_to_is_explained(
    isolated_home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    open_data_folder(isolated_home, tmp_path / "data")

    def refuse(*_: object) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "write_bytes", refuse)
    with pytest.raises(DataFolderError, match="Cannot write to .*Permission denied"):
        open_data_folder(isolated_home, tmp_path / "data")


@pytest.mark.skipif(os.name != "nt", reason="Windows has drive letters")
def test_a_missing_drive_is_explained(isolated_home: Path) -> None:
    letter = next(x for x in "QRSTUVWXYZ" if not Path(f"{x}:\\").exists())
    with pytest.raises(DataFolderError, match="no drive"):
        open_data_folder(isolated_home, Path(f"{letter}:\\lda"))


def test_warnings_when_the_data_may_leave_the_computer() -> None:
    assert location.find_warnings(Path("C:/Users/priya/AppData/Local/lda/data")) == []
    assert "cloud" in location.find_warnings(Path("C:/Users/priya/OneDrive - Work/lda"))[0]
    assert "network" in location.find_warnings(Path("//server/share/lda"))[0]
