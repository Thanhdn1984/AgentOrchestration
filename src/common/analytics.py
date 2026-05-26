"""Workspace-scoped analytics query helpers."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any


class AnalyticsScopeError(ValueError):
    """Raised when an analytics query is attempted without workspace scope."""


def _require_workspace_id(workspace_id: str) -> str:
    if not isinstance(workspace_id, str) or not workspace_id.strip():
        raise AnalyticsScopeError("analytics queries require a non-empty workspace_id")
    return workspace_id.strip()


def scoped_analytics_rows(
    rows: Iterable[Mapping[str, Any]], workspace_id: str
) -> list[Mapping[str, Any]]:
    """Return only rows belonging to ``workspace_id`` before aggregation/export."""
    scoped_workspace = _require_workspace_id(workspace_id)
    scoped = []
    for row in rows:
        if row.get("workspace_id") == scoped_workspace:
            scoped.append(row)
    return scoped


def aggregate_metric_by_name(
    rows: Iterable[Mapping[str, Any]], workspace_id: str
) -> dict[str, float]:
    """Aggregate metric values after applying mandatory workspace scope."""
    totals: dict[str, float] = defaultdict(float)
    for row in scoped_analytics_rows(rows, workspace_id):
        name = row.get("metric") or row.get("name")
        if not isinstance(name, str) or not name:
            continue
        totals[name] += float(row.get("value", 0) or 0)
    return dict(totals)


def export_analytics_rows(
    rows: Iterable[Mapping[str, Any]], workspace_id: str
) -> list[dict[str, Any]]:
    """Export analytics rows only after mandatory workspace scoping."""
    return [dict(row) for row in scoped_analytics_rows(rows, workspace_id)]
