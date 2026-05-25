"""Helpers for removing secrets from logs and delivery records."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

REDACTED = "[REDACTED]"
SENSITIVE_KEY_PARTS = (
    "api_key",
    "apikey",
    "authorization",
    "auth_token",
    "credential",
    "jwt",
    "password",
    "private_key",
    "refresh_token",
    "secret",
    "session",
    "signature",
    "token",
)
SENSITIVE_VALUE_PATTERNS = (
    re.compile(r"Bearer\s+[-._~+/A-Za-z0-9]+=*", re.IGNORECASE),
    re.compile(r"(api[_-]?key|token|secret|password)=([^\s&]+)", re.IGNORECASE),
)


def _is_sensitive_key(key: Any) -> bool:
    normalized = str(key).lower().replace("-", "_")
    return any(part in normalized for part in SENSITIVE_KEY_PARTS)


def redact_secrets(value: Any) -> Any:
    """Return a copy of *value* safe for logs/webhook delivery records."""
    if isinstance(value, Mapping):
        return {
            key: REDACTED if _is_sensitive_key(key) else redact_secrets(item)
            for key, item in value.items()
        }
    if isinstance(value, tuple):
        return tuple(redact_secrets(item) for item in value)
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    if isinstance(value, set):
        return {redact_secrets(item) for item in value}
    if isinstance(value, str):
        redacted = value
        for pattern in SENSITIVE_VALUE_PATTERNS:
            redacted = pattern.sub(lambda m: f"{m.group(1)}={REDACTED}" if len(m.groups()) > 1 else REDACTED, redacted)
        return redacted
    return value
