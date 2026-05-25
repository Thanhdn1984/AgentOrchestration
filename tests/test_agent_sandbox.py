from unittest.mock import patch

import pytest

from src.agent.sandbox import AgentSandbox, CleanupError


def test_cleanup_all_attempts_every_sandbox_and_reports_failures(tmp_path):
    sandbox = AgentSandbox(str(tmp_path))
    sandbox.create("ok")
    sandbox.create("blocked")
    sandbox.create("later")

    original_destroy = sandbox.destroy

    def flaky_destroy(agent_id):
        if agent_id == "blocked":
            raise OSError("permission denied")
        return original_destroy(agent_id)

    with patch.object(sandbox, "destroy", side_effect=flaky_destroy):
        with pytest.raises(CleanupError) as exc:
            sandbox.cleanup_all()

    assert [failure.agent_id for failure in exc.value.failures] == ["blocked"]
    assert "blocked" in str(exc.value)
    assert sandbox.get_path("ok") is None
    assert sandbox.get_path("later") is None
    assert sandbox.get_path("blocked") == tmp_path / "blocked"
