import pytest

from src.sdk.agent import BaseAgent


class DummyAgent(BaseAgent):
    async def setup(self) -> None:
        pass

    async def handle_task(self, task):
        return task

    async def cleanup(self) -> None:
        pass


def test_set_metadata_rejects_empty_key():
    agent = DummyAgent("agent-1", "dummy")

    with pytest.raises(ValueError, match="metadata key must be a non-empty string"):
        agent.set_metadata("", "value")

    assert agent.get_metadata("", "missing") == "missing"


def test_set_metadata_rejects_non_string_key():
    agent = DummyAgent("agent-1", "dummy")

    with pytest.raises(ValueError, match="metadata key must be a non-empty string"):
        agent.set_metadata(None, "value")


def test_set_metadata_accepts_non_empty_string_key():
    agent = DummyAgent("agent-1", "dummy")

    agent.set_metadata("trace_id", "abc123")

    assert agent.get_metadata("trace_id") == "abc123"
