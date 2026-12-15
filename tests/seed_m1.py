"""The seed data for M1, typed from the photos in the project guide.

The people, companies and numbers are made up. The two keys are put together from pieces,
so that this file passes the Git check. The third profile is cut off in the photo.
"""

from __future__ import annotations

PROFILES = {
    "deep-work": {
        "assistant.tone": "neutral",
        "assistant.verbosity": "minimal",
        "assistant.formality": "medium",
        "assistant.persona": "terse-analyst",
        "assistant.model_preference": "fast",
        "notifications.reminders": "urgent_only",
        "notifications.digest": "off",
        "quiet_hours.enabled": "true",
        "quiet_hours.start": "10:00",
        "quiet_hours.end": "13:00",
    },
    "weekend": {
        "assistant.tone": "friendly",
        "assistant.verbosity": "normal",
        "assistant.formality": "low",
        "assistant.persona": "executive-assistant",
        "assistant.model_preference": "balanced",
        "notifications.reminders": "personal_only",
        "notifications.digest": "daily",
        "quiet_hours.enabled": "true",
        "quiet_hours.start": "22:00",
        "quiet_hours.end": "08:00",
    },
    "travel (first line only)": {"assistant.tone": "friendly-professional"},
}

# The text around each value, and the value that must never reach a log.
SENSITIVE = [
    ("Call me on {}", "98450 22334"),
    ("Mobile: {}", "+91 98450 22334"),
    ("Office {}", "080 5550 0100"),
    ("Write to {} about it", "accounts@vendor-nine.example"),
    ("cc {}, please", "billing.team@vendor-nine.example"),
    ("From: <{}>", "meera.iyer@lumora.example"),
    ("Card {} exp 09/27", "4111 1111 1111 1111"),
    ("Card {} exp 09/27", "4111 1111 1111 1112"),
    ("exp 09/27 {}", "cvv 123"),
    ("Aadhaar {}", "1234 5678 9012"),
    ("PAN {}", "ABCDE1234F"),
    ("Passport {}", "Z1234567"),
    ("key {}", "sk-" + "FAKE-9f8e7d6c5b4a39281716"),
    ("aws {}", "AK" + "IAFAKEFAKEFAKE1234"),
    ("Card {}", "१२३४ ५६७८ ९०१२ ३४५६"),
    ("IBAN {}", "GB82 WEST 1234 5698 7654 32"),
]

# These look like card or phone numbers but are not. Hiding them in a log does no harm.
HIDDEN_TO_BE_SAFE = [
    "4111111111111111",  # "Order number ..."
    "2026-0301-4417-8820",  # A customer reference
    "1800 2026 0301",
]

# These are useful in a log and must stay readable.
HARMLESS = [
    "build 3.12.4567.8901",
    "12,34,56,789.00 INR",
    "10.30.2026? no, 10:30 on 26/03",
    "2026-03-16 09:00:00",
]

# A name has no shape, so no pattern can find it. Our code must simply never log such text.
CANNOT_BE_FOUND = "Project codename: Orion. Her middle name is Lakshmi."
