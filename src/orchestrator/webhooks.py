"""Webhook subscription and delivery helpers."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, Tuple


class WebhookError(ValueError):
    """Raised for invalid webhook operations."""


@dataclass(frozen=True)
class WebhookEndpoint:
    id: str
    workspace_id: str
    url: str
    enabled: bool = True
    secret_version: str = "current"


@dataclass
class WebhookDelivery:
    idempotency_key: str
    endpoint_id: str
    workspace_id: str
    event_id: str
    event_type: str
    status: str = "pending"
    attempts: int = 0
    response_status: int | None = None
    payload: Dict[str, Any] = field(default_factory=dict)


class WebhookDeliveryStore:
    """In-memory webhook delivery store with scoped idempotency keys."""

    def __init__(self) -> None:
        self._endpoints: Dict[Tuple[str, str], WebhookEndpoint] = {}
        self._deliveries: Dict[str, WebhookDelivery] = {}

    def register_endpoint(self, endpoint: WebhookEndpoint) -> None:
        self._endpoints[(endpoint.workspace_id, endpoint.id)] = endpoint

    def rotate_endpoint_secret(
        self,
        workspace_id: str,
        endpoint_id: str,
        secret_version: str,
    ) -> None:
        endpoint = self._get_endpoint(workspace_id, endpoint_id)
        self.register_endpoint(
            WebhookEndpoint(
                id=endpoint.id,
                workspace_id=endpoint.workspace_id,
                url=endpoint.url,
                enabled=endpoint.enabled,
                secret_version=secret_version,
            )
        )

    def set_endpoint_enabled(
        self,
        workspace_id: str,
        endpoint_id: str,
        enabled: bool,
    ) -> None:
        endpoint = self._get_endpoint(workspace_id, endpoint_id)
        self.register_endpoint(
            WebhookEndpoint(
                id=endpoint.id,
                workspace_id=endpoint.workspace_id,
                url=endpoint.url,
                enabled=enabled,
                secret_version=endpoint.secret_version,
            )
        )

    def record_delivery(
        self,
        *,
        workspace_id: str,
        endpoint_id: str,
        event_id: str,
        event_type: str,
        payload: Dict[str, Any],
    ) -> WebhookDelivery:
        endpoint = self._get_endpoint(workspace_id, endpoint_id)
        if not endpoint.enabled:
            raise WebhookError("Webhook endpoint is disabled")

        key = self.idempotency_key(endpoint, event_id, event_type)
        existing = self._deliveries.get(key)
        if existing:
            return existing

        safe_payload = {
            key: value
            for key, value in payload.items()
            if not key.startswith("_") and key not in {"internal", "trace", "secret"}
        }
        delivery = WebhookDelivery(
            idempotency_key=key,
            endpoint_id=endpoint.id,
            workspace_id=endpoint.workspace_id,
            event_id=event_id,
            event_type=event_type,
            payload=safe_payload,
        )
        self._deliveries[key] = delivery
        return delivery

    def mark_delivered(
        self,
        idempotency_key: str,
        response_status: int,
    ) -> WebhookDelivery:
        delivery = self._deliveries[idempotency_key]
        if delivery.status == "delivered":
            return delivery
        delivery.status = "delivered"
        delivery.attempts += 1
        delivery.response_status = response_status
        return delivery

    def _get_endpoint(self, workspace_id: str, endpoint_id: str) -> WebhookEndpoint:
        endpoint = self._endpoints.get((workspace_id, endpoint_id))
        if not endpoint:
            raise WebhookError("Webhook endpoint not found in workspace")
        return endpoint

    @staticmethod
    def idempotency_key(
        endpoint: WebhookEndpoint,
        event_id: str,
        event_type: str,
    ) -> str:
        raw = ":".join(
            [
                endpoint.workspace_id,
                endpoint.id,
                endpoint.secret_version,
                event_type,
                event_id,
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
