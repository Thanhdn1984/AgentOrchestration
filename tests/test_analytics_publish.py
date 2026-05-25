import pytest

from src.common.analytics import publish_anonymized_metrics


def test_publish_suppresses_small_group_without_contents():
    result = publish_anonymized_metrics([
        {"workspace_id": "secret-ws", "group_size": 2, "anonymized": True, "tasks": ["a"]}
    ], min_group_size=3)

    assert result.published == []
    assert result.suppressed == [{"index": 0, "reason": "below_anonymity_threshold"}]
    assert "secret-ws" not in str(result.suppressed)
    assert "tasks" not in str(result.suppressed)


def test_publish_allows_boundary_and_large_groups():
    groups = [
        {"metric": "tasks", "group_size": 3, "anonymized": True, "value": 12},
        {"metric": "runs", "group_size": 9, "anonymized": True, "value": 40},
    ]

    result = publish_anonymized_metrics(groups, min_group_size=3)

    assert result.published == groups
    assert result.suppressed == []


def test_publish_blocks_non_anonymized_large_group():
    result = publish_anonymized_metrics([
        {"metric": "tasks", "group_size": 20, "anonymized": False, "value": 12}
    ])

    assert result.published == []
    assert result.suppressed == [{"index": 0, "reason": "below_anonymity_threshold"}]


def test_publish_rejects_invalid_threshold():
    with pytest.raises(ValueError, match="min_group_size must be positive"):
        publish_anonymized_metrics([], min_group_size=0)
