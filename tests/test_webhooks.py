import pytest

from src.api.webhooks import WebhookRegistry


def test_subscription_create_rejects_unknown_event_before_persistence():
    registry = WebhookRegistry()
    with pytest.raises(ValueError, match="unsupported webhook event"):
        registry.create_subscription("ws-a", "https://example.test/hook", ["agent.created", "billing.exported"])
    assert registry._subscriptions == {}


def test_valid_delivery_is_scoped_and_strips_internal_fields():
    registry = WebhookRegistry()
    sub_id = registry.create_subscription("ws-a", "https://example.test/hook", ["agent.created"])
    record = registry.deliver(
        "ws-a",
        sub_id,
        "agent.created",
        {"agent_id": "agent-1", "internal_trace_id": "trace", "_debug": "hidden"},
    )
    assert record["workspace_id"] == "ws-a"
    assert record["payload"] == {"agent_id": "agent-1"}
    assert "internal_trace_id" not in record


def test_delivery_rejects_wrong_workspace_or_unsubscribed_event():
    registry = WebhookRegistry()
    sub_id = registry.create_subscription("ws-a", "https://example.test/hook", ["agent.created"])
    with pytest.raises(ValueError, match="disabled or unavailable"):
        registry.deliver("ws-b", sub_id, "agent.created", {"agent_id": "agent-1"})
    with pytest.raises(ValueError, match="not allowed"):
        registry.deliver("ws-a", sub_id, "run.failed", {"run_id": "run-1"})


def test_retry_is_idempotent_and_disabled_endpoint_fails_closed():
    registry = WebhookRegistry()
    sub_id = registry.create_subscription("ws-a", "https://example.test/hook", ["run.failed"])
    first = registry.deliver("ws-a", sub_id, "run.failed", {"run_id": "run-1", "worker_id": "worker"})
    second = registry.retry("ws-a", sub_id, "run.failed", {"run_id": "run-1", "worker_id": "worker"})
    assert second is first
    assert len(registry._deliveries) == 1
    assert registry.disable_subscription(sub_id, "ws-a") is True
    with pytest.raises(ValueError, match="disabled or unavailable"):
        registry.deliver("ws-a", sub_id, "run.failed", {"run_id": "run-2"})
