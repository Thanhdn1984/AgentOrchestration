from pathlib import Path

import yaml


COMPOSE_FILE = Path(__file__).resolve().parents[1] / "infra" / "docker-compose.yml"


def _compose():
    with COMPOSE_FILE.open() as fh:
        return yaml.safe_load(fh)


def _volumes(service):
    return service.get("volumes") or []


def test_default_worker_profiles_do_not_mount_host_docker_socket():
    compose = _compose()
    for name, service in compose["services"].items():
        profiles = set(service.get("profiles") or ["default"])
        if "builder" in profiles:
            continue
        assert not any("/var/run/docker.sock" in str(volume) for volume in _volumes(service)), name


def test_docker_socket_is_builder_profile_only():
    compose = _compose()
    socket_services = [
        name
        for name, service in compose["services"].items()
        if any("/var/run/docker.sock" in str(volume) for volume in _volumes(service))
    ]
    assert socket_services == ["builder"]
    assert compose["services"]["builder"]["profiles"] == ["builder"]
