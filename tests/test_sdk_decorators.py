import pytest

from src.sdk.decorators import agent


def test_agent_accepts_semantic_version():
    @agent("worker", version="1.2.3-beta.1+build.7")
    class Worker:
        pass

    assert Worker.__agent_config__["version"] == "1.2.3-beta.1+build.7"


@pytest.mark.parametrize("version", ["1", "1.2", "01.2.3", "1.2.x", "latest", 1])
def test_agent_rejects_malformed_version(version):
    with pytest.raises(ValueError, match="semantic version"):
        agent("worker", version=version)
