"""Stops tests from using the network or touching the user's real data.

Python tells an "audit hook" about sensitive actions such as opening a file or connecting
to a server, just before they happen. If our hook raises an error, the action is stopped.

Blocked actions are also remembered, so a test still fails if the code under test catches
our error and carries on.

Limit: the hook only sees this process, not other programs that a test starts.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

NETWORK_EVENTS = {
    "socket.connect",
    "socket.sendto",
    "socket.sendmsg",
    "socket.getaddrinfo",
    "socket.gethostbyname",
}
FILE_EVENTS = {"open", "os.mkdir", "os.remove", "os.rename", "os.listdir", "sqlite3.connect"}

# asyncio talks to itself over a local connection on Windows, so this computer is allowed.
THIS_COMPUTER = {"127.0.0.1", "::1", "localhost"}

# Worked out on import, before any test replaces the environment variables.
REAL_HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "lda"

blocked: list[str] = []


class BlockedByTests(RuntimeError):
    """A test tried to do something that tests must never do."""


def block(action: str) -> None:
    blocked.append(action)
    raise BlockedByTests(f"Tests must not do this: {action}")


def check_address(address: object) -> None:
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, bytes):
        host = host.decode()
    if host is not None and host not in THIS_COMPUTER:
        block(f"use the network ({host})")


def is_in_real_home(path: object) -> bool:
    if not isinstance(path, str | bytes | os.PathLike):
        return False  # For example the number of a file that is already open.
    full = os.path.normcase(os.path.abspath(os.fsdecode(path)))
    home = os.path.normcase(REAL_HOME)
    return full == home or full.startswith(home + os.sep)


def audit(event: str, args: tuple[Any, ...]) -> None:
    if event in NETWORK_EVENTS:
        # These two receive the host first; the others receive the socket first.
        by_name = event in {"socket.getaddrinfo", "socket.gethostbyname"}
        check_address(args[0] if by_name else args[1])
    elif event in FILE_EVENTS and any(is_in_real_home(arg) for arg in args[:2]):
        block("touch the real home folder")


def install() -> None:
    sys.addaudithook(audit)

    # On Windows, asyncio connects without telling audit hooks, so we check it ourselves.
    if sys.platform == "win32":
        from asyncio.windows_events import IocpProactor

        original = IocpProactor.connect

        def connect(self: Any, conn: Any, address: Any) -> Any:
            check_address(address)
            return original(self, conn, address)

        IocpProactor.connect = connect  # type: ignore[method-assign]
