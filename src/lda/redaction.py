"""Hides secrets and personal details in text.

hide_secrets() is for anything shown to the user. Two methods work together:
  1. Exact: the user's real keys are registered at startup and replaced wherever they appear.
  2. By shape: text that looks like a key is replaced even if we have never seen it.

safe_for_logs() also hides email addresses, long numbers (cards, phones, accounts) and ID
numbers, and keeps the text on one line. It hides too much rather than too little: an order
number can look exactly like a card number, and a log needs neither.

Limit: names, and secrets in an ordinary sentence ("my password is ..."), have no
recognisable shape. That is why our code must never log what the user wrote.
"""

from __future__ import annotations

import json
import re
from urllib.parse import quote

from lda.text import to_one_line

HIDDEN = "****"

# Replacing a very short value would damage ordinary text, for example every "abc".
SHORTEST_SECRET = 8

# Each pattern may keep its first group, so "token=abc" becomes "token=****".
# They avoid open-ended repeats inside repeats, which can be very slow on long text.
SHAPES = [
    re.compile(r"()-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----.*?(?:-----END [^-]*-----|\Z)", re.S),
    re.compile(r"()\bsk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"()\bAIza[A-Za-z0-9_-]{30,}"),
    re.compile(r"()\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{30,}"),
    re.compile(r"()\bAKIA[A-Z0-9]{16}\b"),
    re.compile(r"()\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]*"),
    # Authorization: Bearer abc
    re.compile(r"(?i)(\b(?:bearer|basic)[ \t]{1,3})[A-Za-z0-9+/=_.~-]{8,}"),
    # https://name:password@host
    re.compile(r"(://[^\s:/@]{1,100}:)[^\s/@]{1,200}(?=@)"),
    # https://host/path?key=abc
    re.compile(r"(?i)([?&]key=)[^\s&\"']+"),
    # password = "abc", "api_key": "abc", LDA_API_TOKEN=abc. Does not match max_tokens=4000.
    re.compile(
        r"(?i)((?:api[_-]?key|token|secret|password|passwd)[\"']?[ \t]{0,3}[:=][ \t]{0,3})"
        r"(?:\"[^\"\n]*\"|'[^'\n]*'|[^\s,;&\"'}\])]+)"
    ),
]

PERSONAL = [
    re.compile(r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+"),  # Email address
    # Bank account (IBAN), such as GB82 WEST 1234 5698 7654 32
    re.compile(r"\b[A-Z]{2}[0-9]{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"),
    re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),  # Indian tax number (PAN)
    re.compile(r"\b[A-Z][0-9]{7}\b"),  # Passport
    re.compile(r"(?i)\bcvv\W{0,3}\d{3,4}\b"),
    # Ten or more digits, with spaces, dashes or brackets between them: cards, phones, accounts
    # and Aadhaar. \d includes Hindi and other digits. The colon keeps "2026-12-15 10:30".
    re.compile(r"(?<!\w)\+?\d(?:[ ()-]{0,2}\d){9,}(?![\w:])"),
]


class Redactor:
    def __init__(self) -> None:
        self._known: tuple[str, ...] = ()

    def register(self, secret: str) -> None:
        """Remember a real secret so that it is always hidden."""
        if len(secret) < SHORTEST_SECRET:
            raise ValueError(f"A secret must have at least {SHORTEST_SECRET} characters.")
        # The same secret looks different inside a web address or inside JSON.
        forms = {secret, quote(secret, safe=""), json.dumps(secret)[1:-1]}
        # Longest first, so a secret that contains another one is hidden completely.
        self._known = tuple(sorted({*self._known, *forms}, key=len, reverse=True))

    def hide(self, text: str) -> str:
        for secret in self._known:
            text = text.replace(secret, HIDDEN)
        for shape in SHAPES:
            text = shape.sub(rf"\g<1>{HIDDEN}", text)
        return text


# The whole application shares this one, so a key registered once is hidden everywhere.
_shared = Redactor()


def register_secret(secret: str) -> None:
    _shared.register(secret)


def hide_secrets(text: str) -> str:
    return _shared.hide(text)


def safe_for_logs(text: str) -> str:
    """Hide secrets and personal details, and keep the text on one line."""
    text = hide_secrets(text)
    for pattern in PERSONAL:
        text = pattern.sub(HIDDEN, text)
    return to_one_line(text)
