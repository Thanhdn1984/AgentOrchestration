import asyncio
import importlib.util
from pathlib import Path

_scheduler_path = Path(__file__).resolve().parents[1] / "src" / "orchestrator" / "scheduler.py"
_spec = importlib.util.spec_from_file_location("scheduler_module", _scheduler_path)
_scheduler_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_scheduler_module)
TaskScheduler = _scheduler_module.TaskScheduler


def test_failed_task_retry_preserves_artifact_dependency_payload():
    scheduler = TaskScheduler()
    artifacts = {"report": {"path": "artifacts/report.json", "sha256": "abc123"}}
    task_id = scheduler.enqueue(
        {"type": "workflow-step", "depends_on": ["prepare"], "artifacts": artifacts},
        queue="workflow",
        priority=7,
    )

    first = asyncio.run(scheduler.dequeue("workflow"))
    assert first["id"] == task_id
    assert scheduler.fail(task_id)

    retried = asyncio.run(scheduler.dequeue("workflow"))
    assert retried["id"] == task_id
    assert retried["depends_on"] == ["prepare"]
    assert retried["artifacts"] == artifacts
    assert retried["retries"] == 1


def test_scheduled_retry_keeps_original_queue_and_priority():
    scheduler = TaskScheduler()
    task_id = scheduler.schedule(
        {"type": "workflow-step", "artifacts": {"input": "artifact-1"}},
        delay=-1,
        queue="workflow",
        priority=9,
    )

    task = asyncio.run(scheduler.dequeue("workflow"))
    assert task["id"] == task_id
    assert task["priority"] == 9
    assert task["queue"] == "workflow"
    assert task["artifacts"] == {"input": "artifact-1"}
