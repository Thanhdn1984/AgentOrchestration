import pytest

from src.sdk.decorators import agent


def test_agent_decorator_accepts_semantic_versions():
    @agent("worker", version="1.2.3")
    class Worker:
        pass

    @agent("preview", version="2.0.0-rc.1+build.5")
    class Preview:
        pass

    assert Worker.__agent_config__["version"] == "1.2.3"
    assert Preview.__agent_config__["version"] == "2.0.0-rc.1+build.5"


@pytest.mark.parametrize(
    "version",
    [
        "1",
        "1.2",
        "1.2.3.4",
        "01.2.3",
        "1.02.3",
        "1.2.x",
        "latest",
        "v1.2.3",
        "1.2.3-",
        "1.2.3+",
    ],
)
def test_agent_decorator_rejects_malformed_versions(version):
    with pytest.raises(ValueError, match="semantic version"):
        agent("worker", version=version)


def test_agent_decorator_rejects_non_string_version():
    with pytest.raises(TypeError, match="must be a string"):
        agent("worker", version=1)
