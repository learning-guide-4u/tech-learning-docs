"""API keys and the local API token.

They come only from environment variables or the .env file, never from config.toml. They are
held in a type that prints as ********** so that printing one by accident shows nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from pydantic import SecretStr

from lda.errors import LdaError

API_TOKEN = "LDA_API_TOKEN"

# A fixed list, so that a typo such as LDA_OPNAI_API_KEY is reported instead of being
# accepted as the key of an unknown provider.
PROVIDER_KEYS = {
    "openai": "LDA_OPENAI_API_KEY",
    "anthropic": "LDA_ANTHROPIC_API_KEY",
    "google": "LDA_GOOGLE_API_KEY",
}

SECRET_NAMES = frozenset({API_TOKEN, *PROVIDER_KEYS.values()})

# The token guards the local API, so it must be hard to guess. We cannot choose how long a
# provider's keys are; 8 is the shortest that redaction can hide safely.
SHORTEST = {name: 8 for name in SECRET_NAMES} | {API_TOKEN: 16}


class MissingKeyError(LdaError):
    code = "missing_key"


def problem_with(name: str, value: str) -> str | None:
    """Say what is wrong with a secret, without ever repeating it."""
    if len(value) < SHORTEST[name]:
        return f"is too short. It needs at least {SHORTEST[name]} characters"
    if any(character in "\"'" or not "!" <= character <= "~" for character in value):
        return "contains a space, a quote mark or another character that keys never have"
    return None


@dataclass(frozen=True)
class Secrets:
    _values: Mapping[str, SecretStr] = field(default_factory=dict)

    def is_set(self, name: str) -> bool:
        return name in self._values

    @property
    def api_token(self) -> SecretStr:
        return self._get(API_TOKEN, "The local API needs a token.")

    def provider_key(self, provider: str) -> SecretStr:
        """The key for one LLM provider.

        The app starts without any key. This error appears only when something needs one.
        """
        return self._get(PROVIDER_KEYS[provider], f'There is no API key for "{provider}".')

    def _get(self, name: str, message: str) -> SecretStr:
        if name not in self._values:
            raise MissingKeyError(
                message, hint=f"Add {name} to the .env file in your home folder, then restart."
            )
        return self._values[name]
