"""Starts and stops the parts of the app in the right order.

settings -> data folder -> run records -> logging -> react to changed settings
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from lda import logs, observability
from lda.observability.reader import delete_old_runs
from lda.settings.loader import LoadedSettings
from lda.settings.manager import Change, SettingsManager
from lda.storage.location import DataFolder, DataFolderError, Mode, open_data_folder

log = logging.getLogger(__name__)


@dataclass
class App:
    settings: SettingsManager
    data: DataFolder | None  # None only if need_data is False and the folder has a problem
    data_problem: DataFolderError | None = None


@contextmanager
def start(
    overrides: Iterable[str] = (),
    *,
    need_data: bool = True,
    data_mode: Mode = "normal",
    quiet_screen: bool = False,
) -> Iterator[App]:
    """Start the app for the length of a "with" block.

    need_data: False lets commands such as "lda config set" work while the data folder is
    missing. Otherwise the user could not correct its path.
    """
    manager = SettingsManager(overrides)
    settings = manager.current.settings
    app = App(manager, data=None)
    try:
        app.data = open_data_folder(manager.home, settings.storage.data_dir, data_mode)
    except DataFolderError as error:
        if need_data:
            raise
        app.data_problem = error

    observability.configure(app.data.observability if app.data else None)
    logs.start_logging(
        app.data.logs if app.data else None,
        level=settings.logging.level,
        console_format=settings.logging.console_format,
        quiet_screen=quiet_screen,
    )

    def react(now: LoadedSettings, change: Change) -> None:
        logs.set_level(now.settings.logging.level)
        delete_old_files(app)

    manager.subscribe(react)
    try:
        delete_old_files(app)
        yield app
    finally:
        manager.stop()
        observability.configure(None)
        logs.stop_logging()


def delete_old_files(app: App) -> None:
    if app.data is None:
        return
    settings = app.settings.current.settings
    old_logs = logs.delete_old_logs(app.data.logs, settings.logging.retention_days)
    old_runs = delete_old_runs(app.data.observability, settings.observability.retention_days)
    if old_logs or old_runs:
        log.info("Deleted %s old log files and %s old days of run records.", old_logs, old_runs)
