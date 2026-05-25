import json
import logging

from src.common.logging import StructuredFormatter
from src.common.redaction import REDACTED, redact_secrets


def test_redact_secrets_nested_delivery_record():
    payload = {
        "event": "webhook.failed",
        "authorization": "Bearer live-token",
        "headers": {"X-Webhook-Secret": "super-secret", "Content-Type": "application/json"},
        "attempts": [{"callback_url": "https://example.test/hook?api_key=abc123"}],
    }

    redacted = redact_secrets(payload)

    assert redacted["authorization"] == REDACTED
    assert redacted["headers"]["X-Webhook-Secret"] == REDACTED
    assert "abc123" not in redacted["attempts"][0]["callback_url"]
    assert "api_key=[REDACTED]" in redacted["attempts"][0]["callback_url"]
    assert redacted["event"] == "webhook.failed"


def test_structured_formatter_redacts_webhook_failure_log_message_and_request_id():
    record = logging.LogRecord(
        name="webhook.delivery",
        level=logging.ERROR,
        pathname=__file__,
        lineno=1,
        msg="delivery failed Authorization=Bearer secret-token callback_url=https://e.test/hook?token=raw",
        args=(),
        exc_info=None,
    )
    record.request_id = "req?secret=request-secret"

    formatted = json.loads(StructuredFormatter().format(record))

    assert "secret-token" not in formatted["message"]
    assert "token=raw" not in formatted["message"]
    assert "request-secret" not in formatted["request_id"]
    assert "[REDACTED]" in formatted["message"]
