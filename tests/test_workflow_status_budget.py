from src.orchestrator.workflow import WorkflowManager, WorkflowStep


def test_workflow_status_summary_omits_expanded_results_by_default():
    manager = WorkflowManager()
    workflow = manager.create_workflow("large", "large graph")
    step = WorkflowStep("big", lambda: "x" * 10000)
    workflow.add_step(step)
    assert manager.execute_workflow(workflow.id)

    status = manager.get_workflow_status(workflow.id)

    assert status["id"] == workflow.id
    assert status["status"] == "completed"
    assert status["step_count"] == 1
    assert "result" not in status["steps"][0]
    assert status["steps"][0]["result_size"] >= 10000


def test_workflow_status_expansion_is_budgeted():
    manager = WorkflowManager(status_response_budget_bytes=200)
    workflow = manager.create_workflow("large", "large graph")
    workflow.add_step(WorkflowStep("big", lambda: {"payload": "x" * 10000}))
    assert manager.execute_workflow(workflow.id)

    status = manager.get_workflow_status(workflow.id, expand=True)

    assert status["truncated"] is True
    assert status["budget_bytes"] == 200
    assert "result" not in status["steps"][0]
    assert status["steps"][0]["result_truncated"] is True
    assert status["steps"][0]["result_size"] > 200


def test_workflow_status_expands_small_results_within_budget():
    manager = WorkflowManager(status_response_budget_bytes=1000)
    workflow = manager.create_workflow("small", "small graph")
    workflow.add_step(WorkflowStep("ok", lambda: {"payload": "ok"}))
    assert manager.execute_workflow(workflow.id)

    status = manager.get_workflow_status(workflow.id, expand=True)

    assert status["truncated"] is False
    assert status["steps"][0]["result"] == {"payload": "ok"}
    assert status["steps"][0]["result_truncated"] is False
