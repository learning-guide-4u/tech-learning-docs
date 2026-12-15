from __future__ import annotations

import json
from urllib.parse import quote

import pytest
from fake_secrets import BODY, FAKE_SECRETS

from lda import clock
from lda.redaction import HIDDEN, Redactor, hide_secrets, register_secret

# No recognisable shape, so it can only be hidden after it is registered.
PLAIN = "correct horse/battery+staple"


@pytest.mark.parametrize("secret", FAKE_SECRETS.values(), ids=FAKE_SECRETS.keys())
def test_text_that_looks_like_a_secret_is_hidden(secret: str) -> None:
    result = hide_secrets(f"before {secret} after")
    assert BODY[:16] not in result
    assert HIDDEN in result
    assert result.startswith("before ")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Authorization: Bearer abc.def-123456", f"Authorization: Bearer {HIDDEN}"),
        ("https://priya:hunter2@host/x", f"https://priya:{HIDDEN}@host/x"),
        ("GET /models?key=abc123&page=2", f"GET /models?key={HIDDEN}&page=2"),
        ("to" + "ken=abc, user=priya", f"token={HIDDEN}, user=priya"),
        ("{'api_" + "key': 'abc', 'n': 1}", "{'api_key': " + HIDDEN + ", 'n': 1}"),
    ],
)
def test_the_useful_part_stays(text: str, expected: str) -> None:
    assert hide_secrets(text) == expected


def test_whole_private_key_is_hidden() -> None:
    begin, end = "-----BEGIN " + "PRIVATE KEY-----", "-----END " + "PRIVATE KEY-----"
    assert hide_secrets(f"a {begin}\nline1\nline2\n{end} b") == f"a {HIDDEN} b"
    assert hide_secrets(f"a {begin}\nline1\ncut off") == f"a {HIDDEN}"


@pytest.mark.parametrize(
    "text",
    [
        "max_tokens=4000, total tokens: 512",
        "token_count=7",
        "The secretary asked for a password reset.",
        "run_20261215T101530Z_9f2c4e7ab1d05836",
        "ask-me-anything-about-this-long-title",
        "https://example.com:8000/path",
        "मीटिंग कल है",
    ],
)
def test_ordinary_text_is_not_changed(text: str) -> None:
    assert hide_secrets(text) == text


@pytest.mark.parametrize("time", ["first", "second"])
def test_registered_secret_is_hidden_in_every_form(time: str) -> None:
    # Runs twice: the second run proves that a secret is forgotten between tests.
    assert PLAIN in hide_secrets(PLAIN)
    register_secret(PLAIN)
    for form in (PLAIN, quote(PLAIN, safe=""), json.dumps({"k": PLAIN}), repr(PLAIN)):
        result = hide_secrets(f"x {form} y")
        assert "horse" not in result and "staple" not in result


def test_secret_inside_another_secret_is_fully_hidden() -> None:
    redactor = Redactor()
    redactor.register("abcdefgh")
    redactor.register("abcdefgh-longer")
    assert redactor.hide("[abcdefgh-longer]") == f"[{HIDDEN}]"


def test_hiding_twice_gives_the_same_result() -> None:
    for secret in FAKE_SECRETS.values():
        once = hide_secrets(secret)
        assert hide_secrets(once) == once


def test_secret_too_short_to_hide_is_refused() -> None:
    with pytest.raises(ValueError, match="at least 8") as caught:
        register_secret("abc")
    assert "abc" not in str(caught.value)


@pytest.mark.parametrize(
    "piece", ["a-", "a_", "token ", "://a:", "-----BEGIN ", "eyJ", "sk-", " ", "bearer "]
)
def test_long_strange_text_is_not_slow(piece: str) -> None:
    text = piece * (200_000 // len(piece))
    started = clock.monotonic()
    hide_secrets(text)
    assert clock.monotonic() - started < 2
