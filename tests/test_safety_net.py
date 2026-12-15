"""The safety net itself must work, or every other test could be unsafe."""

from __future__ import annotations

import asyncio
import contextlib
import os
import socket
import sqlite3
from pathlib import Path

import pytest
import safety_net
from safety_net import REAL_HOME, BlockedByTests

# Reserved for documentation, so it never belongs to a real server.
OUTSIDE = ("192.0.2.1", 80)


def expect_blocked(count: int = 1) -> None:
    """Confirm the action was remembered, then forget it so this test can pass."""
    assert len(safety_net.blocked) == count
    safety_net.blocked.clear()


def test_connection_is_blocked() -> None:
    with socket.socket() as sock, pytest.raises(BlockedByTests):
        sock.connect(OUTSIDE)
    expect_blocked()


def test_looking_up_a_name_is_blocked() -> None:
    with pytest.raises(BlockedByTests):
        socket.getaddrinfo("example.com", 443)
    expect_blocked()


def test_udp_is_blocked() -> None:
    with socket.socket(type=socket.SOCK_DGRAM) as sock, pytest.raises(BlockedByTests):
        sock.sendto(b"hello", OUTSIDE)
    expect_blocked()


@pytest.mark.parametrize("host", ["192.0.2.1", "example.com"])
def test_async_connection_is_blocked(host: str) -> None:
    async def connect() -> None:
        await asyncio.open_connection(host, 80)

    with pytest.raises(BlockedByTests):
        asyncio.run(connect())
    expect_blocked()


def test_connection_to_this_computer_is_allowed() -> None:
    with (
        socket.create_server(("127.0.0.1", 0)) as server,
        socket.create_connection(server.getsockname()) as client,
    ):
        assert client.getpeername() == server.getsockname()


def test_blocked_action_is_remembered_when_the_error_is_hidden() -> None:
    with contextlib.suppress(Exception):
        socket.getaddrinfo("example.com", 443)
    expect_blocked()


def test_real_home_is_blocked() -> None:
    with pytest.raises(BlockedByTests):
        (REAL_HOME / "config.toml").read_text()
    with pytest.raises(BlockedByTests):
        REAL_HOME.mkdir()
    with pytest.raises(BlockedByTests):
        sqlite3.connect(REAL_HOME / "data.db")
    expect_blocked(3)


def test_each_test_gets_its_own_home(isolated_home: Path, tmp_path: Path) -> None:
    assert os.environ["LDA_HOME"] == str(isolated_home)
    assert isolated_home.is_relative_to(tmp_path)
    assert Path.home().is_relative_to(tmp_path)
    assert [name for name in os.environ if name.startswith("LDA_")] == ["LDA_HOME"]
