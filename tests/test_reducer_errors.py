import pytest

from src.orchestrator.engine import OrchestrationEngine


def test_reducer_errors_are_persisted_separately_for_stale_revision():
    engine = OrchestrationEngine()
    task = {"id": "task-1", "state": "queued", "revision": 1}

    assert engine._reduce_task_state(task, "running", expected_revision=1)
    assert not engine._reduce_task_state(task, "completed", expected_revision=1)

    assert task["state"] == "running"
    assert task["revision"] == 2
    assert engine.reducer_errors == [
        {
            "task_id": "task-1",
            "reason": "stale_revision",
            "attempted_state": "completed",
            "current_state": "running",
            "expected_revision": 1,
            "actual_revision": 2,
        }
    ]


def test_reducer_errors_preserve_terminal_lifecycle_state():
    engine = OrchestrationEngine()
    task = {"id": "task-2", "state": "completed", "revision": 4}

    assert not engine._reduce_task_state(task, "running", expected_revision=4)

    assert task["state"] == "completed"
    assert task["revision"] == 4
    assert engine.reducer_errors[0]["reason"] == "terminal_state"
