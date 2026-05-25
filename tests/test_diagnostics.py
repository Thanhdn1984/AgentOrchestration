from src.common.diagnostics import build_diagnostics_bundle, redact_sensitive


def test_diagnostics_redacts_representative_config_fields():
    bundle = build_diagnostics_bundle(
        config={
            "api_token": "tok_live",
            "database": {"password": "pw", "host": "db.internal"},
            "tenant": "acme",
        },
        environ={"AO_ENV": "prod", "AWS_SECRET_ACCESS_KEY": "do-not-include"},
    )

    assert bundle["config"]["api_token"] == "[REDACTED]"
    assert bundle["config"]["database"]["password"] == "[REDACTED]"
    assert bundle["config"]["database"]["host"] == "db.internal"
    assert bundle["config"]["tenant"] == "acme"
    assert bundle["environment"] == {"AO_ENV": "prod"}


def test_diagnostics_redacts_nested_connector_payloads():
    bundle = build_diagnostics_bundle(
        connectors={
            "slack": {
                "credential_id": "cred-1",
                "settings": {"webhook_secret": "hook", "channel": "ops"},
            },
            "db": {"replicas": [{"password": "pw1"}, {"authToken": "tok2"}]},
        }
    )

    assert bundle["connectors"]["slack"]["credential_id"] == "[REDACTED]"
    assert bundle["connectors"]["slack"]["settings"]["webhook_secret"] == "[REDACTED]"
    assert bundle["connectors"]["slack"]["settings"]["channel"] == "ops"
    assert bundle["connectors"]["db"]["replicas"][0]["password"] == "[REDACTED]"
    assert bundle["connectors"]["db"]["replicas"][1]["authToken"] == "[REDACTED]"


def test_redaction_applies_recursively_to_lists_and_tuples():
    redacted = redact_sensitive({"items": [{"secret": "s"}, ( {"token": "t"}, )]})

    assert redacted["items"][0]["secret"] == "[REDACTED]"
    assert redacted["items"][1][0]["token"] == "[REDACTED]"
