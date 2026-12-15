"""Starting the app, and reacting to changed settings while it runs."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import pytest

from lda.app import start
from lda.storage.location import DataFolderError


def test_a_running_app_reacts_to_changed_settings(isolated_home: Path) -> None:
    with start() as app:
        assert app.data is not None
        old_day = app.data.observability / "2020-01-01"
        old_day.mkdir()
        ten_days_old = app.data.logs / "lda-20200101T000000Z-1-1.jsonl"
        ten_days_old.write_text("")
        moment = ten_days_old.stat().st_mtime - 10 * 86400
        os.utime(ten_days_old, (moment, moment))

        (isolated_home / "config.toml").write_text(
            '[logging]\nlevel = "DEBUG"\nretention_days = 5\n'
        )
        app.settings.look()
        app.settings.look()
        assert logging.getLogger("lda").level == logging.DEBUG
        assert not ten_days_old.exists() and not old_day.exists()


def test_the_app_does_not_start_without_its_data(isolated_home: Path, tmp_path: Path) -> None:
    with start() as app:
        assert app.data is not None
        app.data.path.rename(tmp_path / "unplugged")
    with pytest.raises(DataFolderError), start():
        pytest.fail("It must not start.")
    with start(need_data=False) as app:
        assert app.data is None and app.data_problem is not None
