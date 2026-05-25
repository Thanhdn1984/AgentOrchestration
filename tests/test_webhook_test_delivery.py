from fastapi.testclient import TestClient

from src.api.server import create_app


def test_webhook_test_delivery_redacts_real_secrets():
    client = TestClient(create_app())

    response = client.post(
        "/api/v2/webhooks/test-delivery",
        params={"endpoint_url": "https://example.com/hook", "workspace_id": "ws-1"},
        headers={"Authorization": "Bearer test-token"},
        json={
            "event": "ping",
            "secret": "real-secret",
            "token": "real-token",
            "api_key": "real-key",
            "authorization": "Bearer real",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["workspace_id"] == "ws-1"
    assert body["payload"] == {"event": "ping"}


def test_webhook_test_delivery_rejects_invalid_endpoint_before_delivery():
    client = TestClient(create_app())

    response = client.post(
        "/api/v2/webhooks/test-delivery",
        params={"endpoint_url": "not-a-url", "workspace_id": "ws-1"},
        headers={"Authorization": "Bearer test-token"},
        json={"event": "ping"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid endpoint URL"


def test_webhook_test_delivery_requires_workspace_scope():
    client = TestClient(create_app())

    response = client.post(
        "/api/v2/webhooks/test-delivery",
        params={"endpoint_url": "https://example.com/hook", "workspace_id": ""},
        headers={"Authorization": "Bearer test-token"},
        json={"event": "ping"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "workspace_id is required"
