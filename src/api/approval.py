"""Human-step approval service."""

from enum import Enum
from typing import Dict, Optional

from fastapi import HTTPException


class RunState(Enum):
    PENDING_APPROVAL = "pending_approval"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


_TERMINAL_STATES = {
    RunState.COMPLETED,
    RunState.FAILED,
    RunState.CANCELLED,
}


class ApprovalService:
    """Validate run state before mutating human approval records."""

    def __init__(self):
        self._runs: Dict[str, Dict[str, str]] = {}
        self.approval_mutations = 0

    def set_run(self, run_id: str, state: RunState, step_id: str = "human-step") -> None:
        self._runs[run_id] = {"state": state.value, "step_id": step_id}

    def get_run(self, run_id: str) -> Optional[Dict[str, str]]:
        return self._runs.get(run_id)

    def approve_human_step(self, run_id: str, step_id: str) -> Dict[str, str]:
        if not isinstance(run_id, str) or not run_id.strip():
            raise HTTPException(status_code=400, detail="run_id is required")
        if not isinstance(step_id, str) or not step_id.strip():
            raise HTTPException(status_code=400, detail="step_id is required")

        run = self.get_run(run_id)
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")

        try:
            state = RunState(run.get("state"))
        except ValueError:
            raise HTTPException(status_code=409, detail="Run state is invalid")

        if state in _TERMINAL_STATES:
            raise HTTPException(status_code=409, detail="Run is already terminal")
        if state is not RunState.PENDING_APPROVAL:
            raise HTTPException(status_code=409, detail="Run is not awaiting approval")
        if run.get("step_id") != step_id:
            raise HTTPException(status_code=404, detail="Approval step not found")

        self.approval_mutations += 1
        run["state"] = RunState.RUNNING.value
        return {"run_id": run_id, "step_id": step_id, "status": "approved"}
