from pathlib import Path

import yaml


def test_default_compose_profiles_do_not_mount_host_docker_socket():
    compose = yaml.safe_load(Path("infra/docker-compose.yml").read_text())

    offenders = []
    for name, service in compose["services"].items():
        profiles = set(service.get("profiles", []))
        if "builder" in profiles:
            continue
        for volume in service.get("volumes", []) or []:
            source = volume.get("source") if isinstance(volume, dict) else str(volume).split(":", 1)[0]
            if source == "/var/run/docker.sock":
                offenders.append(name)

    assert offenders == []


def test_container_builds_require_explicit_builder_profile():
    compose = yaml.safe_load(Path("infra/docker-compose.yml").read_text())
    builder = compose["services"]["builder"]

    assert "builder" in builder.get("profiles", [])
    assert builder.get("privileged") is True
    assert all("/var/run/docker.sock" not in str(v) for v in builder.get("volumes", []) or [])
