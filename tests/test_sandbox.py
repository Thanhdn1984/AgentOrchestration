import pytest

from src.agent.sandbox import AgentSandbox, ResourceLimits


def test_apply_limits_rejects_disk_limit_until_supported():
    sandbox = AgentSandbox()
    sandbox.create("agent-1")

    with pytest.raises(NotImplementedError, match="disk_mb"):
        sandbox.apply_limits("agent-1", ResourceLimits(disk_mb=1))


def test_apply_limits_allows_explicitly_disabled_disk_limit(monkeypatch):
    calls = []
    monkeypatch.setattr("src.agent.sandbox.resource.setrlimit", lambda *args: calls.append(args))

    sandbox = AgentSandbox()
    sandbox.create("agent-1")
    sandbox.apply_limits("agent-1", ResourceLimits(cpu_time=2, memory_mb=3, disk_mb=None))

    assert len(calls) == 2
