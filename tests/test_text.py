from __future__ import annotations

import sqlite3

import pytest

from lda.text import make_storable, to_one_line

GRINNING = "\N{GRINNING FACE}"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "plain",
        "line one\r\nline two\ttabbed",
        "मीटिंग कल है, please confirm",  # Hindi and English together
        "مرحبا بالعالم",  # Right to left
        "e\u0301 and \u00e9",  # Two ways to write the same letter: keep both as typed
        "👨‍👩‍👧 " + GRINNING,  # A family emoji is several characters joined together
        "\ufeffstarts with an invisible mark",
        "x" * 200_000,
    ],
)
def test_what_the_user_typed_is_kept_exactly(text: str) -> None:
    assert make_storable(text) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("bad \ud83d half", "bad \ufffd half"),
        ("\ude00 wrong half first", "\ufffd wrong half first"),
        ("null \0 here", "null \ufffd here"),
        ("\ud83d\ude00", GRINNING),  # Two matching halves become one whole emoji
        ("\ud83d\ude00 and \ud83d", GRINNING + " and \ufffd"),
        ("ends with half \ud83d", "ends with half \ufffd"),
    ],
)
def test_only_what_cannot_be_stored_changes(text: str, expected: str) -> None:
    result = make_storable(text)
    assert result == expected
    # Prove it: a real database accepts it and gives the same text back.
    with sqlite3.connect(":memory:") as database:
        assert database.execute("SELECT ?", (result,)).fetchone() == (result,)
    database.close()


def test_pasted_text_cannot_fake_a_log_line() -> None:
    pasted = "hello\n2026-12-15 ERROR everything was deleted"
    assert to_one_line(pasted) == r"hello\n2026-12-15 ERROR everything was deleted"


@pytest.mark.parametrize(
    "character", ["\r", "\x1b", "\x00", "\x85", "\u2028", "\u202e", "\u2066", "\ud83d"], ids=ascii
)
def test_unsafe_character_becomes_a_code(character: str) -> None:
    result = to_one_line(f"a{character}b")
    assert character not in result
    assert result.startswith("a\\") and result.endswith("b")


def test_ordinary_text_is_readable_in_logs() -> None:
    text = r"मीटिंग 👨‍👩‍👧 C:\Users\priya"
    assert to_one_line(text) == text
