"""Made-up secrets, shared by the tests for the Git check and for redaction.

They are put together from pieces ("sk-" + ...), so these files pass the Git check too.
"""

BODY = "FAKE0123456789" * 3

FAKE_SECRETS = {
    "openai": "sk-" + "proj-" + BODY,
    "anthropic": "sk-" + "ant-api03-" + BODY,
    "google": "AI" + "za" + BODY,
    "github": "gh" + "p_" + BODY,
    "aws": "AK" + "IA" + BODY[:16],
    "private key": "-----BEGIN " + "RSA PRIVATE KEY-----",
    "our token": "LDA_API_TOKEN" + "=" + BODY,
    "our provider key": "LDA_OPENAI_API_KEY" + ' = "' + BODY + '"',
    "password": "pass" + 'word = "' + BODY + '"',
    "json token": '"to' + 'ken": "' + BODY + '"',
}

# A local API token that has no recognisable shape.
LOCAL_TOKEN = "a-made-up-" + "local-value-123"
TOKEN_LINE = "LDA_API_TOKEN" + "="
