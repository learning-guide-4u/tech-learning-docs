"""Safe handling of text that contains unusual characters."""

from __future__ import annotations

import re
from collections.abc import Iterable
from difflib import get_close_matches

REPLACEMENT = "\N{REPLACEMENT CHARACTER}"  # Shown as a question mark in a diamond.

# Characters that could change how a line of log or console output looks:
#   control characters, including new line and the one that starts colour codes
#   two special line separators
#   marks that reverse the direction of the text after them
#   broken halves of characters
# Ordinary joining marks are left alone: Hindi and many emoji need them.
UNSAFE_IN_ONE_LINE = re.compile(
    "[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069\ud800-\udfff]"
)


def make_storable(text: str) -> str:
    """Return the text unchanged, except for the few characters that cannot be saved.

    Emoji and similar characters can arrive as two halves. Matching halves are joined again;
    a half on its own, or a null character, becomes the replacement character.
    """
    text = text.replace("\0", REPLACEMENT)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        text = text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
    return text


def to_one_line(text: str) -> str:
    r"""Show special characters as codes such as \n, so text stays on one line.

    For logs and the console only. Never use it on text that will be saved for the user.
    """
    return UNSAFE_IN_ONE_LINE.sub(lambda match: ascii(match[0])[1:-1], text)


def closest(word: str, options: Iterable[str]) -> str | None:
    """The option the user most likely meant, or None if nothing is similar enough."""
    by_lowercase = {option.casefold(): option for option in options}
    matches = get_close_matches(word[:100].casefold(), by_lowercase, n=1, cutoff=0.7)
    return by_lowercase[matches[0]] if matches else None
