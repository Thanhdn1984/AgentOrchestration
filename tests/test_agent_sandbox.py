from pathlib import Path

import pytest

from src.agent.sandbox import AgentSandbox, ResourceLimits


def test_enforce_disk_limit_raises_when_sandbox_exceeds_limit(tmp_path):
    sandbox = AgentSandbox(str(tmp_path))
    path = sandbox.create("agent-1")
    (path / "payload.bin").write_bytes(b"x" * 2048)

    with pytest.raises(RuntimeError, match="disk limit exceeded"):
        sandbox.enforce_disk_limit("agent-1", ResourceLimits(disk_mb=0))


def test_enforce_disk_limit_allows_within_limit(tmp_path):
    sandbox = AgentSandbox(str(tmp_path))
    path = sandbox.create("agent-1")
    (path / "payload.bin").write_bytes(b"x" * 1024)

    sandbox.enforce_disk_limit("agent-1", ResourceLimits(disk_mb=1))
    assert Path(path).exists()
