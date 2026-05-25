from fastapi import HTTPException

from src.api.approval import ApprovalService, RunState


def test_approve_pending_human_step_mutates_run_once():
    service = ApprovalService()
    service.set_run("run-1", RunState.PENDING_APPROVAL, "step-1")

    result = service.approve_human_step("run-1", "step-1")

    assert result == {"run_id": "run-1", "step_id": "step-1", "status": "approved"}
    assert service.get_run("run-1")["state"] == RunState.RUNNING.value
    assert service.approval_mutations == 1


def test_approve_running_run_fails_before_mutation():
    service = ApprovalService()
    service.set_run("run-1", RunState.RUNNING, "step-1")

    try:
        service.approve_human_step("run-1", "step-1")
    except HTTPException as exc:
        assert exc.status_code == 409
        assert exc.detail == "Run is not awaiting approval"
    else:
        raise AssertionError("expected HTTPException")

    assert service.get_run("run-1")["state"] == RunState.RUNNING.value
    assert service.approval_mutations == 0


def test_approve_terminal_run_fails_before_mutation():
    service = ApprovalService()
    service.set_run("run-1", RunState.COMPLETED, "step-1")

    try:
        service.approve_human_step("run-1", "step-1")
    except HTTPException as exc:
        assert exc.status_code == 409
        assert exc.detail == "Run is already terminal"
    else:
        raise AssertionError("expected HTTPException")

    assert service.approval_mutations == 0


def test_approve_malformed_run_id_fails_before_lookup_or_mutation():
    class GuardedApprovalService(ApprovalService):
        def get_run(self, run_id):  # pragma: no cover - should not be reached
            raise AssertionError("lookup must not run for malformed run_id")

    service = GuardedApprovalService()

    try:
        service.approve_human_step("", "step-1")
    except HTTPException as exc:
        assert exc.status_code == 400
        assert exc.detail == "run_id is required"
    else:
        raise AssertionError("expected HTTPException")

    assert service.approval_mutations == 0
