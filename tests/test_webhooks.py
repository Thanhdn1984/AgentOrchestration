import pytest

from src.orchestrator.webhooks import (
    WebhookDeliveryStore,
    WebhookEndpoint,
    WebhookError,
)


def test_records_valid_delivery_once_and_hides_internal_fields():
    store = WebhookDeliveryStore()
    store.register_endpoint(WebhookEndpoint("ep1", "ws1", "https://example.test/hook"))

    delivery = store.record_delivery(
        workspace_id="ws1",
        endpoint_id="ep1",
        event_id="evt1",
        event_type="agent.finished",
        payload={"result": "ok", "_trace": "hidden", "secret": "hidden"},
    )

    assert delivery.status == "pending"
    assert delivery.payload == {"result": "ok"}
    assert delivery.workspace_id == "ws1"


def test_retries_return_same_delivery_and_do_not_increment_attempts_twice():
    store = WebhookDeliveryStore()
    store.register_endpoint(WebhookEndpoint("ep1", "ws1", "https://example.test/hook"))

    first = store.record_delivery(
        workspace_id="ws1",
        endpoint_id="ep1",
        event_id="evt1",
        event_type="agent.finished",
        payload={"result": "ok"},
    )
    retry = store.record_delivery(
        workspace_id="ws1",
        endpoint_id="ep1",
        event_id="evt1",
        event_type="agent.finished",
        payload={"result": "duplicate"},
    )
    delivered = store.mark_delivered(first.idempotency_key, 200)
    delivered_again = store.mark_delivered(first.idempotency_key, 200)

    assert retry is first
    assert retry.payload == {"result": "ok"}
    assert delivered_again is delivered
    assert delivered.attempts == 1


def test_rejects_disabled_endpoint_delivery():
    store = WebhookDeliveryStore()
    store.register_endpoint(WebhookEndpoint("ep1", "ws1", "https://example.test/hook"))
    store.set_endpoint_enabled("ws1", "ep1", False)

    with pytest.raises(WebhookError, match="disabled"):
        store.record_delivery(
            workspace_id="ws1",
            endpoint_id="ep1",
            event_id="evt1",
            event_type="agent.finished",
            payload={},
        )


def test_workspace_isolation_and_secret_rotation_scope_idempotency():
    store = WebhookDeliveryStore()
    store.register_endpoint(WebhookEndpoint("ep1", "ws1", "https://example.test/hook"))
    store.register_endpoint(WebhookEndpoint("ep1", "ws2", "https://example.test/hook"))

    ws1 = store.record_delivery(
        workspace_id="ws1",
        endpoint_id="ep1",
        event_id="evt1",
        event_type="agent.finished",
        payload={},
    )
    ws2 = store.record_delivery(
        workspace_id="ws2",
        endpoint_id="ep1",
        event_id="evt1",
        event_type="agent.finished",
        payload={},
    )
    store.rotate_endpoint_secret("ws1", "ep1", "rotated")
    rotated = store.record_delivery(
        workspace_id="ws1",
        endpoint_id="ep1",
        event_id="evt1",
        event_type="agent.finished",
        payload={},
    )

    assert ws1.idempotency_key != ws2.idempotency_key
    assert rotated.idempotency_key != ws1.idempotency_key
    with pytest.raises(WebhookError, match="not found"):
        store.record_delivery(
            workspace_id="ws2",
            endpoint_id="missing",
            event_id="evt1",
            event_type="agent.finished",
            payload={},
        )
