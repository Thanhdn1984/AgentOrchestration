import json
import subprocess

import pytest

from scripts import registry_digest_smoke


def test_digest_must_match_release_metadata(tmp_path, monkeypatch):
    meta = tmp_path / "release.json"
    meta.write_text(json.dumps({"image_digest": "sha256:expected"}))

    calls = []

    def fake_run(cmd):
        calls.append(cmd)
        if cmd[:3] == ["docker", "buildx", "imagetools"]:
            return subprocess.CompletedProcess(cmd, 0, '{"manifest":{"digest":"sha256:expected"}}', "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(registry_digest_smoke, "run", fake_run)

    assert registry_digest_smoke.main.__wrapped__ if False else True
    monkeypatch.setattr(
        "sys.argv",
        ["registry_digest_smoke", "--image", "ghcr.io/acme/agent:1.0", "--metadata", str(meta), "--smoke-cmd", "docker run --rm {image} --version"],
    )
    assert registry_digest_smoke.main() == 0
    assert ["docker", "pull", "ghcr.io/acme/agent@sha256:expected"] in calls
    assert ["docker", "run", "--rm", "ghcr.io/acme/agent@sha256:expected", "--version"] in calls


def test_digest_mismatch_fails_release(tmp_path, monkeypatch):
    meta = tmp_path / "release.json"
    meta.write_text(json.dumps({"image_digest": "sha256:expected"}))

    def fake_run(cmd):
        return subprocess.CompletedProcess(cmd, 0, '{"manifest":{"digest":"sha256:other"}}', "")

    monkeypatch.setattr(registry_digest_smoke, "run", fake_run)
    monkeypatch.setattr("sys.argv", ["registry_digest_smoke", "--image", "ghcr.io/acme/agent:1.0", "--metadata", str(meta)])

    with pytest.raises(RuntimeError, match="digest mismatch"):
        registry_digest_smoke.main()
