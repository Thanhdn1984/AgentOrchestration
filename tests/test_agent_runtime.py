import subprocess

import pytest

from src.agent.runtime import AgentRuntime, RuntimeState


def test_start_rejects_reserved_child_environment_overrides():
    runtime = AgentRuntime()

    with pytest.raises(ValueError, match="AO_AGENT_ID"):
        runtime.start("expected-agent", ["python3", "-c", "print('unused')"], env={"AO_AGENT_ID": "spoofed-agent"})

    assert runtime.get_state("expected-agent") == RuntimeState.STOPPED
    assert "expected-agent" not in runtime._processes


def test_start_sets_runtime_owned_agent_id_after_user_env(monkeypatch):
    captured = {}

    class FakeProcess:
        pid = 12345

        def poll(self):
            return None

    def fake_popen(command, env, stdout, stderr):
        captured["env"] = env
        captured["command"] = command
        captured["stdout"] = stdout
        captured["stderr"] = stderr
        return FakeProcess()

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    runtime = AgentRuntime()

    assert runtime.start("agent-123", ["agent-bin"], env={"CUSTOM_KEY": "custom-value"}) is True
    assert captured["env"]["AO_AGENT_ID"] == "agent-123"
    assert captured["env"]["CUSTOM_KEY"] == "custom-value"
    assert runtime.get_state("agent-123") == RuntimeState.RUNNING
