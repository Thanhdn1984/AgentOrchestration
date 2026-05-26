import pytest
from fastapi import HTTPException

from src.api.webhooks import WebhookRegistry, public_payload




def test_create_subscription_rejects_events_outside_allowlist_before_persisting():
    registry = WebhookRegistry({"workflow.completed"})

    with pytest.raises(HTTPException) as exc:
        registry.create_subscription("workspace-a", "https://hooks.example.test/a", ["admin.dump"])

    assert exc.value.status_code == 400
    assert registry._subscriptions == {}


def test_valid_delivery_is_scoped_and_strips_internal_fields():
    registry = WebhookRegistry({"workflow.completed"})
    subscription = registry.create_subscription(
        "workspace-a", "https://hooks.example.test/a", ["workflow.completed"]
    )

    record = registry.deliver(
        subscription.id,
        workspace_id="workspace-a",
        event_type="workflow.completed",
        payload={"result": "ok", "trace_id": "internal", "token": "secret"},
        delivery_id="delivery-1",
    )

    assert record["status"] == "queued"
    assert record["payload"] == {"result": "ok"}
    assert public_payload(record)["payload"]["result"] == "ok"


def test_delivery_rejects_wrong_workspace_disabled_and_disallowed_event():
    registry = WebhookRegistry({"workflow.completed", "workflow.failed"})
    subscription = registry.create_subscription(
        "workspace-a", "https://hooks.example.test/a", ["workflow.completed"]
    )

    with pytest.raises(HTTPException) as wrong_workspace:
        registry.deliver(subscription.id, workspace_id="workspace-b", event_type="workflow.completed", payload={}, delivery_id="d1")
    assert wrong_workspace.value.status_code == 404

    with pytest.raises(HTTPException) as disallowed:
        registry.deliver(subscription.id, workspace_id="workspace-a", event_type="workflow.failed", payload={}, delivery_id="d2")
    assert disallowed.value.status_code == 400

    registry.set_enabled(subscription.id, False)
    with pytest.raises(HTTPException) as disabled:
        registry.deliver(subscription.id, workspace_id="workspace-a", event_type="workflow.completed", payload={}, delivery_id="d3")
    assert disabled.value.status_code == 410


def test_delivery_retry_is_idempotent_but_conflicting_payload_is_rejected():
    registry = WebhookRegistry({"workflow.completed"})
    subscription = registry.create_subscription(
        "workspace-a", "https://hooks.example.test/a", ["workflow.completed"]
    )

    first = registry.deliver(
        subscription.id,
        workspace_id="workspace-a",
        event_type="workflow.completed",
        payload={"result": "ok"},
        delivery_id="delivery-1",
    )
    retry = registry.deliver(
        subscription.id,
        workspace_id="workspace-a",
        event_type="workflow.completed",
        payload={"result": "ok"},
        delivery_id="delivery-1",
    )
    assert retry is first

    with pytest.raises(HTTPException) as conflict:
        registry.deliver(
            subscription.id,
            workspace_id="workspace-a",
            event_type="workflow.completed",
            payload={"result": "changed"},
            delivery_id="delivery-1",
        )
    assert conflict.value.status_code == 409


def test_rotated_endpoint_version_is_recorded_for_delivery():
    registry = WebhookRegistry({"workflow.completed"})
    subscription = registry.create_subscription(
        "workspace-a", "https://hooks.example.test/a", ["workflow.completed"]
    )
    registry.rotate_endpoint(subscription.id, "https://hooks.example.test/b")

    record = registry.deliver(
        subscription.id,
        workspace_id="workspace-a",
        event_type="workflow.completed",
        payload={},
        delivery_id="delivery-1",
    )

    assert record["endpoint"] == "https://hooks.example.test/b"
    assert record["endpoint_version"] == 2
