import pytest

from src.orchestrator.workflow import Workflow, WorkflowStep


def noop():
    return "ok"


def test_workflow_rejects_duplicate_parameter_aliases_before_registration(caplog):
    workflow = Workflow("wf")
    step = WorkflowStep(
        "input",
        noop,
        parameters=[
            {"name": "customer_id", "aliases": ["id", "customer"]},
            {"name": "account_id", "aliases": ["ID"]},
        ],
    )

    with pytest.raises(ValueError, match="duplicate parameter alias"):
        workflow.add_step(step)

    assert workflow.steps == []
    assert workflow.get_step(step.id) is None
    assert "workflow parameter alias rejected" in caplog.text


def test_workflow_accepts_unique_parameter_aliases():
    workflow = Workflow("wf")
    step = WorkflowStep(
        "input",
        noop,
        parameters=[
            {"name": "customer_id", "aliases": ["customer", "client"]},
            {"name": "account_id", "aliases": ["account"]},
        ],
    )

    assert workflow.add_step(step) is workflow
    assert workflow.get_step(step.id) is step
