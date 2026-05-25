"""Analytics warehouse publication safeguards."""

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping


@dataclass(frozen=True)
class AnalyticsPublishResult:
    """Result of filtering metric groups for analytics publication."""

    published: List[Dict[str, Any]]
    suppressed: List[Dict[str, Any]]


def _group_size(group: Mapping[str, Any]) -> int:
    for key in ("group_size", "sample_size", "count"):
        value = group.get(key)
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            return value
    return 0


def publish_anonymized_metrics(
    groups: Iterable[Mapping[str, Any]],
    *,
    min_group_size: int = 5,
) -> AnalyticsPublishResult:
    """Filter aggregate metrics before publishing to analytics warehouse.

    Upstream callers may mark groups as anonymized, but the publish boundary must
    fail closed for groups below the configured anonymity threshold. Suppression
    reports intentionally omit metric contents and identifiers.
    """

    if min_group_size < 1:
        raise ValueError("min_group_size must be positive")

    published: List[Dict[str, Any]] = []
    suppressed: List[Dict[str, Any]] = []

    for index, group in enumerate(groups):
        size = _group_size(group)
        anonymized = bool(group.get("anonymized", False))
        if not anonymized or size < min_group_size:
            suppressed.append({"index": index, "reason": "below_anonymity_threshold"})
            continue
        published.append(dict(group))

    return AnalyticsPublishResult(published=published, suppressed=suppressed)
