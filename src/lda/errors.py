"""The one kind of error this project raises on purpose.

Every planned error says what went wrong, how to fix it, and has a short code that
programs can check. Anything else that is raised is a bug.
"""

from __future__ import annotations


class LdaError(Exception):
    """Base for all planned errors. Each area of the project makes its own subclass.

    Never put a secret, or text the user wrote, in the message or the hint: both can be
    shown on screen and written to logs.
    """

    code = "error"

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint

    def explain(self) -> str:
        """The full text to show a person."""
        return self.message if self.hint is None else f"{self.message}\n{self.hint}"
