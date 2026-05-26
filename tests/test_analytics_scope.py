import pytest

from src.common.analytics import (
    AnalyticsScopeError,
    aggregate_metric_by_name,
    export_analytics_rows,
    scoped_analytics_rows,
)


ROWS = [
    {"workspace_id": "alpha", "metric": "runs", "value": 2},
    {"workspace_id": "beta", "metric": "runs", "value": 99},
    {"workspace_id": "alpha", "metric": "runs", "value": 3},
    {"workspace_id": "beta", "metric": "tokens", "value": 50},
]


def test_scope_is_applied_before_aggregation():
    assert aggregate_metric_by_name(ROWS, "alpha") == {"runs": 5.0}


def test_export_is_workspace_isolated():
    exported = export_analytics_rows(ROWS, "beta")
    assert exported == [
        {"workspace_id": "beta", "metric": "runs", "value": 99},
        {"workspace_id": "beta", "metric": "tokens", "value": 50},
    ]


def test_direct_queries_without_scope_are_blocked():
    with pytest.raises(AnalyticsScopeError):
        scoped_analytics_rows(ROWS, "")
