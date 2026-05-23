from src.agent.registry import AgentRegistry


def test_update_configs_rejects_empty_batch_without_mutating_existing_config():
    registry = AgentRegistry()
    agent_id = registry.register("agent-1", "worker.processor", {"limit": 1})

    assert registry.update_configs({}) is False

    assert registry.get(agent_id)["config"] == {"limit": 1}


def test_update_configs_rejects_unknown_agent_without_partial_success():
    registry = AgentRegistry()
    agent_id = registry.register("agent-1", "worker.processor", {"limit": 1})

    result = registry.update_configs({agent_id: {"limit": 2}, "missing-id": {"limit": 3}})

    assert result is False
    assert registry.get(agent_id)["config"] == {"limit": 1}


def test_update_configs_applies_valid_batch_atomically():
    registry = AgentRegistry()
    first_id = registry.register("agent-1", "worker.processor", {"limit": 1})
    second_id = registry.register("agent-2", "worker.analyzer", {"limit": 5})

    result = registry.update_configs({first_id: {"limit": 2}, second_id: {"limit": 6}})

    assert result is True
    assert registry.get(first_id)["config"] == {"limit": 2}
    assert registry.get(second_id)["config"] == {"limit": 6}
