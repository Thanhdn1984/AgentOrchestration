"""Canary rollout analysis for worker deployments."""

from dataclasses import dataclass
from typing import Dict, Mapping


@dataclass(frozen=True)
class CanaryThresholds:
    max_error_rate: float = 0.05
    max_queue_depth: int = 100
    max_processing_latency_seconds: float = 30.0
    max_lease_renewal_failures: int = 0


class CanaryDecision:
    def __init__(self, promote: bool, rollback: bool, reasons: Dict[str, str], dashboard: Dict):
        self.promote = promote
        self.rollback = rollback
        self.reasons = reasons
        self.dashboard = dashboard


class WorkerCanaryAnalyzer:
    """Evaluates process, scheduler, and worker metrics before promotion."""

    def __init__(self, thresholds: CanaryThresholds | None = None):
        self.thresholds = thresholds or CanaryThresholds()

    def evaluate(self, metrics: Mapping) -> CanaryDecision:
        scheduler = dict(metrics.get("scheduler", {}))
        worker = dict(metrics.get("worker", {}))
        http = dict(metrics.get("http", {}))
        reasons: Dict[str, str] = {}

        error_rate = float(http.get("error_rate", 0.0))
        queue_depth = int(scheduler.get("queue_depth", 0))
        latency = float(scheduler.get("processing_latency_seconds", 0.0))
        lease_failures = int(worker.get("lease_renewal_failures", 0))

        if error_rate > self.thresholds.max_error_rate:
            reasons["http.error_rate"] = "error rate exceeds canary threshold"
        if queue_depth > self.thresholds.max_queue_depth:
            reasons["scheduler.queue_depth"] = "queue backlog exceeds canary threshold"
        if latency > self.thresholds.max_processing_latency_seconds:
            reasons["scheduler.processing_latency_seconds"] = "processing latency exceeds canary threshold"
        if lease_failures > self.thresholds.max_lease_renewal_failures:
            reasons["worker.lease_renewal_failures"] = "lease renewal failures require rollback"

        dashboard = {
            "http": {"error_rate": error_rate},
            "scheduler": {"queue_depth": queue_depth, "processing_latency_seconds": latency},
            "worker": {"lease_renewal_failures": lease_failures},
        }
        return CanaryDecision(promote=not reasons, rollback=bool(reasons), reasons=reasons, dashboard=dashboard)
