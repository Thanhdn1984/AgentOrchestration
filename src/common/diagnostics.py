"""Support diagnostics helpers with recursive secret redaction."""

import os
from typing import Any, Dict

SENSITIVE_KEY_PARTS = ("token", "secret", "password", "credential")
APPROVED_ENV_KEYS = ("AO_ENV", "AO_REGION", "AO_VERSION")


def is_sensitive_key(key: Any) -> bool:
    key_text = str(key).lower()
    return any(part in key_text for part in SENSITIVE_KEY_PARTS)


def redact_sensitive(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "[REDACTED]" if is_sensitive_key(key) else redact_sensitive(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_sensitive(item) for item in value)
    return value


def build_diagnostics_bundle(
    config: Dict[str, Any] | None = None,
    connectors: Dict[str, Any] | None = None,
    environ: Dict[str, str] | None = None,
) -> Dict[str, Any]:
    env = os.environ if environ is None else environ
    return {
        "config": redact_sensitive(config or {}),
        "connectors": redact_sensitive(connectors or {}),
        "environment": {key: env[key] for key in APPROVED_ENV_KEYS if key in env},
    }
