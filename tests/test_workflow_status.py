from src.orchestrator.workflow import WorkflowManager, WorkflowStep, StepStatus


def test_expanded_workflow_status_is_bounded_and_audited():
    manager = WorkflowManager(max_status_steps=3, max_status_result_bytes=12)
    workflow = manager.create_workflow("large graph")
    for i in range(5):
        step = WorkflowStep(f"step-{i}", lambda: "x" * 100)
        step.status = StepStatus.COMPLETED
        step.result = {"payload": "secret-ish runtime data that is too large"}
        workflow.add_step(step)
    workflow.status = StepStatus.RUNNING

    status = manager.workflow_status(workflow.id, expand=True)

    assert status["workflow_id"] == workflow.id
    assert len(status["steps"]) == 3
    assert status["truncated"] is True
    assert status["omitted_steps"] == 2
    assert all(step["result"] == "<truncated>" for step in status["steps"])
    assert manager.status_audit_records()[-1] == {
        "workflow_id": workflow.id,
        "decision": "bounded_status_response",
        "step_count": 5,
        "returned_steps": 3,
        "omitted_steps": 2,
        "max_status_steps": 3,
    }


def test_status_snapshot_rejects_stale_revision():
    manager = WorkflowManager()
    workflow = manager.create_workflow("revision guard")
    revision = workflow.revision
    workflow.add_step(WorkflowStep("changed", lambda: None))

    status = manager.workflow_status(workflow.id, expected_revision=revision)

    assert status["deferred"] is True
    assert status["reason"] == "stale_revision"
    assert status["status"] == StepStatus.PENDING.value
    assert manager.status_audit_records()[-1]["decision"] == "defer_stale_status_snapshot"
