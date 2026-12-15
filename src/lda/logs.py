"""Logging: messages that help to find the cause of a problem.

  Screen: short lines for people, or JSON if logging.console_format says so.
  File:   one JSON object on each line, in <data folder>/logs.

Both carry the run ID, so a log line leads to the record of the run and back.

Every line passes through safe_for_logs, which hides secrets and personal details. Even so,
our rule is to log IDs and sizes, never what the user wrote.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
import traceback
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TextIO

from lda import clock
from lda.observability import current_run_id
from lda.redaction import safe_for_logs

LARGEST_FILE = 10_000_000  # bytes
FILE_NAME = re.compile(r"lda-[0-9]{8}T[0-9]{6}Z-[0-9]+-[0-9]+\.jsonl")


def message_of(record: logging.LogRecord) -> str:
    try:
        return safe_for_logs(record.getMessage())
    except Exception:
        # A mistake in our own log call must not lose the message or stop the app.
        return safe_for_logs(f"{record.msg} (the details could not be added)")


def error_of(record: logging.LogRecord) -> str | None:
    if not record.exc_info or record.exc_info[0] is None:
        return None
    lines = "".join(traceback.format_exception(*record.exc_info)).splitlines()
    return "\n".join(safe_for_logs(line) for line in lines)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = {
            "ts": clock.to_text(datetime.fromtimestamp(record.created, UTC)),
            "level": record.levelname,
            "logger": record.name,
            "run_id": current_run_id(),
            "message": message_of(record),
        }
        error = error_of(record)
        if error:
            line["error"] = error
        return json.dumps(line, ensure_ascii=False)


class HumanFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        time = datetime.fromtimestamp(record.created).strftime("%H:%M:%S")
        text = f"{time} {record.levelname:<7} {message_of(record)}"
        run_id = current_run_id()
        if run_id:
            text += f"  [{run_id}]"
        error = error_of(record)
        return f"{text}\n{error}" if error else text


class OurHandler(logging.Handler):
    def handleError(self, record: logging.LogRecord) -> None:  # noqa: N802
        """If a line cannot be written, carry on.

        Python's usual behaviour is to print the original message on screen, before our
        protection has been applied to it.
        """


class ScreenHandler(OurHandler, logging.StreamHandler[TextIO]):
    pass


class FileHandler(OurHandler):
    """Writes to a file that belongs to this process only, and starts a new one when it is full.

    Python's own rotation renames files, which Windows refuses while another program has the
    file open. Here nothing is ever renamed. The file is created with the first message, so
    short commands that log nothing leave nothing behind.
    """

    def __init__(self, folder: Path, largest: int = LARGEST_FILE) -> None:
        super().__init__()
        self.folder = folder
        self.largest = largest
        self.part = 0
        self.stamp = f"{clock.now():%Y%m%dT%H%M%SZ}-{os.getpid()}"
        self.file: TextIO | None = None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if self.file is None or self.file.tell() >= self.largest:
                self.open_next()
            assert self.file is not None
            self.file.write(self.format(record) + "\n")
            self.file.flush()
        except Exception:
            self.handleError(record)

    def open_next(self) -> None:
        if self.file is not None:
            self.file.close()
            self.file = None
        self.part += 1
        path = self.folder / f"lda-{self.stamp}-{self.part}.jsonl"
        self.file = open(path, "a", encoding="utf-8", newline="\n")  # noqa: SIM115

    def close(self) -> None:
        if self.file is not None:
            self.file.close()
            self.file = None
        super().close()


def start_logging(
    folder: Path | None, *, level: str, console_format: str, quiet_screen: bool = False
) -> None:
    """Set up logging for the whole program. Calling it again replaces the earlier set-up.

    quiet_screen: show only warnings and errors on screen, for commands that print an answer.
    """
    stop_logging()
    screen = ScreenHandler(sys.stderr)
    screen.setFormatter(JsonFormatter() if console_format == "json" else HumanFormatter())
    if quiet_screen:
        screen.setLevel(logging.WARNING)

    root = logging.getLogger()
    root.addHandler(screen)
    root.setLevel(logging.WARNING)  # Other libraries: only warnings and errors
    set_level(level)
    logging.captureWarnings(True)

    if folder is not None:
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            logging.getLogger(__name__).warning("Logs cannot be saved: %s", type(error).__name__)
            return
        file = FileHandler(folder)
        file.setFormatter(JsonFormatter())
        root.addHandler(file)


def stop_logging() -> None:
    root = logging.getLogger()
    for handler in list(root.handlers):
        if isinstance(handler, OurHandler):
            root.removeHandler(handler)
            handler.close()
    logging.captureWarnings(False)


def set_level(level: str) -> None:
    """How much detail our own code logs. Can be changed at any time."""
    logging.getLogger("lda").setLevel(level)


def delete_old_logs(folder: Path, keep_days: int) -> int:
    """Delete log files not written to for longer than the limit. Other files are left alone."""
    oldest = (clock.now() - timedelta(days=keep_days)).timestamp()
    deleted = 0
    for path in folder.glob("lda-*.jsonl"):
        try:
            if FILE_NAME.fullmatch(path.name) and path.stat().st_mtime < oldest:
                path.unlink()
                deleted += 1
        except OSError:
            continue  # In use by another process. It will be deleted next time.
    return deleted
