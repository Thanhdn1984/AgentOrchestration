import pytest

from src.orchestrator.engine import ArchivedRunError, OrchestrationEngine


def test_archived_run_rejects_late_event():
    engine = OrchestrationEngine()
    run_id = "run-1"

    engine.archive_run(run_id)

    with pytest.raises(ArchivedRunError):
        engine.record_run_event(run_id, {"type": "worker_message"})

    assert engine.get_run_events(run_id) == []


def test_active_run_accepts_event_then_rejects_after_archive():
    engine = OrchestrationEngine()
    run_id = "run-2"

    assert engine.record_run_event(run_id, {"type": "worker_message", "payload": "ok"})
    assert engine.get_run_events(run_id) == [{"type": "worker_message", "payload": "ok"}]

    engine.archive_run(run_id)

    with pytest.raises(ArchivedRunError):
        engine.record_run_event(run_id, {"type": "late_worker_message"})

    assert engine.get_run_events(run_id) == [{"type": "worker_message", "payload": "ok"}]
