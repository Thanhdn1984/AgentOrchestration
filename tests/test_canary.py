import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("canary", Path("src/orchestrator/canary.py"))
canary = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(canary)
CanaryThresholds = canary.CanaryThresholds
WorkerCanaryAnalyzer = canary.WorkerCanaryAnalyzer



def test_canary_promotes_when_http_scheduler_and_worker_metrics_are_healthy():
    decision = WorkerCanaryAnalyzer().evaluate({
        "http": {"error_rate": 0.01},
        "scheduler": {"queue_depth": 5, "processing_latency_seconds": 2.0},
        "worker": {"lease_renewal_failures": 0},
    })

    assert decision.promote is True
    assert decision.rollback is False
    assert decision.reasons == {}
    assert decision.dashboard["scheduler"]["queue_depth"] == 5
    assert "worker" in decision.dashboard


def test_canary_fails_promotion_when_queue_backlog_or_latency_exceeds_thresholds():
    analyzer = WorkerCanaryAnalyzer(CanaryThresholds(max_queue_depth=10, max_processing_latency_seconds=3.0))

    decision = analyzer.evaluate({
        "http": {"error_rate": 0.0},
        "scheduler": {"queue_depth": 11, "processing_latency_seconds": 3.5},
        "worker": {"lease_renewal_failures": 0},
    })

    assert decision.promote is False
    assert decision.rollback is True
    assert "scheduler.queue_depth" in decision.reasons
    assert "scheduler.processing_latency_seconds" in decision.reasons


def test_canary_rolls_back_on_worker_lease_renewal_failures():
    decision = WorkerCanaryAnalyzer().evaluate({
        "http": {"error_rate": 0.0},
        "scheduler": {"queue_depth": 0, "processing_latency_seconds": 0.1},
        "worker": {"lease_renewal_failures": 1},
    })

    assert decision.promote is False
    assert decision.rollback is True
    assert decision.reasons["worker.lease_renewal_failures"] == "lease renewal failures require rollback"
