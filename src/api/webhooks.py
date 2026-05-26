"""Webhook subscription validation and delivery helpers."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set, Tuple
from urllib.parse import urlparse

from fastapi import HTTPException

INTERNAL_ONLY_FIELDS = {"_internal", "debug", "trace", "trace_id", "secret", "token"}
DEFAULT_ALLOWED_EVENTS = {"agent.created", "agent.updated", "agent.deleted", "workflow.completed", "workflow.failed"}


def _normalize_events(events: Iterable[str]) -> List[str]:
    normalized: List[str] = []
    for event in events:
        if not isinstance(event, str) or not event.strip():
            raise HTTPException(status_code=400, detail="Webhook event types must be non-empty strings")
        normalized.append(event.strip())
    if not normalized:
        raise HTTPException(status_code=400, detail="At least one webhook event type is required")
    return normalized


def _validate_events(events: Iterable[str], allowlist: Set[str]) -> List[str]:
    normalized = _normalize_events(events)
    invalid = sorted({event for event in normalized if event not in allowlist})
    if invalid:
        raise HTTPException(status_code=400, detail={"invalid_events": invalid})
    return normalized


def _validate_endpoint(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise HTTPException(status_code=400, detail="Webhook endpoint must be an absolute https URL")
    return url


def public_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Strip integration-internal fields from outbound delivery records."""
    return {key: value for key, value in payload.items() if key not in INTERNAL_ONLY_FIELDS}


@dataclass
class WebhookSubscription:
    id: str
    workspace_id: str
    endpoint: str
    events: Set[str]
    enabled: bool = True
    endpoint_version: int = 1
    deliveries: Dict[Tuple[str, str], Dict[str, Any]] = field(default_factory=dict)


class WebhookRegistry:
    """In-memory webhook registry with fail-closed create and idempotent delivery."""

    def __init__(self, allowed_events: Optional[Iterable[str]] = None) -> None:
        self.allowed_events = set(allowed_events or DEFAULT_ALLOWED_EVENTS)
        self._subscriptions: Dict[str, WebhookSubscription] = {}
        self._next_id = 1

    def create_subscription(self, workspace_id: str, endpoint: str, events: Iterable[str]) -> WebhookSubscription:
        if not workspace_id:
            raise HTTPException(status_code=400, detail="workspace_id is required")
        endpoint = _validate_endpoint(endpoint)
        validated_events = _validate_events(events, self.allowed_events)
        subscription = WebhookSubscription(
            id=f"wh_{self._next_id}",
            workspace_id=workspace_id,
            endpoint=endpoint,
            events=set(validated_events),
        )
        self._next_id += 1
        self._subscriptions[subscription.id] = subscription
        return subscription

    def set_enabled(self, subscription_id: str, enabled: bool) -> None:
        self._subscriptions[subscription_id].enabled = enabled

    def rotate_endpoint(self, subscription_id: str, endpoint: str) -> None:
        subscription = self._subscriptions[subscription_id]
        subscription.endpoint = _validate_endpoint(endpoint)
        subscription.endpoint_version += 1

    def deliver(
        self,
        subscription_id: str,
        *,
        workspace_id: str,
        event_type: str,
        payload: Mapping[str, Any],
        delivery_id: str,
    ) -> Dict[str, Any]:
        subscription = self._subscriptions[subscription_id]
        clean_payload = public_payload(payload)
        payload_hash = hashlib.sha256(repr(sorted(clean_payload.items())).encode()).hexdigest()
        key = (delivery_id, event_type)

        if key in subscription.deliveries:
            previous = subscription.deliveries[key]
            if previous["payload_hash"] != payload_hash:
                raise HTTPException(status_code=409, detail="Conflicting retry payload")
            return previous

        if subscription.workspace_id != workspace_id:
            raise HTTPException(status_code=404, detail="Webhook subscription not found")
        if not subscription.enabled:
            raise HTTPException(status_code=410, detail="Webhook subscription disabled")
        if event_type not in self.allowed_events or event_type not in subscription.events:
            raise HTTPException(status_code=400, detail="Webhook event type is not allowed")

        record = {
            "delivery_id": delivery_id,
            "subscription_id": subscription.id,
            "workspace_id": workspace_id,
            "endpoint": subscription.endpoint,
            "endpoint_version": subscription.endpoint_version,
            "event_type": event_type,
            "payload": clean_payload,
            "payload_hash": payload_hash,
            "status": "queued",
        }
        subscription.deliveries[key] = record
        return record


webhooks = WebhookRegistry()
