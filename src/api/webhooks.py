"""Webhook subscription validation and idempotent delivery helpers."""

import hashlib
import time
import uuid
from typing import Any, Dict, Iterable, List, Optional, Set

ALLOWED_WEBHOOK_EVENTS: Set[str] = {
    "agent.created",
    "agent.updated",
    "agent.deleted",
    "run.completed",
    "run.failed",
}

INTERNAL_WEBHOOK_FIELDS = {"internal_trace_id", "worker_id", "attempt_token", "secret"}


class WebhookRegistry:
    """In-memory webhook registry with strict event allowlist enforcement."""

    def __init__(self, allowed_events: Optional[Iterable[str]] = None):
        self.allowed_events = set(allowed_events or ALLOWED_WEBHOOK_EVENTS)
        self._subscriptions: Dict[str, Dict[str, Any]] = {}
        self._deliveries: Dict[str, Dict[str, Any]] = {}

    def create_subscription(self, workspace_id: str, endpoint_url: str, events: List[str]) -> str:
        validated_events = self._validate_events(events)
        subscription_id = str(uuid.uuid4())
        now = time.time()
        self._subscriptions[subscription_id] = {
            "id": subscription_id,
            "workspace_id": workspace_id,
            "endpoint_url": endpoint_url,
            "events": validated_events,
            "enabled": True,
            "created_at": now,
            "updated_at": now,
        }
        return subscription_id

    def disable_subscription(self, subscription_id: str, workspace_id: str) -> bool:
        subscription = self.get_subscription(subscription_id, workspace_id)
        if not subscription:
            return False
        subscription["enabled"] = False
        subscription["updated_at"] = time.time()
        return True

    def get_subscription(self, subscription_id: str, workspace_id: str) -> Optional[Dict[str, Any]]:
        subscription = self._subscriptions.get(subscription_id)
        if not subscription or subscription["workspace_id"] != workspace_id:
            return None
        return subscription

    def deliver(self, workspace_id: str, subscription_id: str, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        subscription = self.get_subscription(subscription_id, workspace_id)
        if not subscription or not subscription.get("enabled"):
            raise ValueError("webhook subscription is disabled or unavailable")
        if event_type not in subscription["events"] or event_type not in self.allowed_events:
            raise ValueError("event type is not allowed for this subscription")
        delivery_key = self._delivery_key(workspace_id, subscription_id, event_type, payload)
        if delivery_key in self._deliveries:
            return self._deliveries[delivery_key]
        record = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "subscription_id": subscription_id,
            "event_type": event_type,
            "endpoint_url": subscription["endpoint_url"],
            "payload": self._public_payload(payload),
            "status": "queued",
            "attempts": 1,
            "created_at": time.time(),
        }
        self._deliveries[delivery_key] = record
        return record

    def retry(self, workspace_id: str, subscription_id: str, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.deliver(workspace_id, subscription_id, event_type, payload)

    def _validate_events(self, events: List[str]) -> List[str]:
        if not isinstance(events, list) or not events:
            raise ValueError("webhook events must be a non-empty list")
        normalized: List[str] = []
        seen = set()
        for event in events:
            if not isinstance(event, str) or not event.strip():
                raise ValueError("webhook events must be non-empty strings")
            event = event.strip()
            if event not in self.allowed_events:
                raise ValueError(f"unsupported webhook event: {event}")
            if event not in seen:
                normalized.append(event)
                seen.add(event)
        return normalized

    def _delivery_key(self, workspace_id: str, subscription_id: str, event_type: str, payload: Dict[str, Any]) -> str:
        public_payload = repr(sorted(self._public_payload(payload).items())).encode("utf-8")
        digest = hashlib.sha256(public_payload).hexdigest()
        return f"{workspace_id}:{subscription_id}:{event_type}:{digest}"

    def _public_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return {key: value for key, value in payload.items() if key not in INTERNAL_WEBHOOK_FIELDS and not key.startswith("_")}
