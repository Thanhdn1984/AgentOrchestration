from pathlib import Path

from scripts.audit_docker_context import audit, parse_size


def test_parse_size_supports_units():
    assert parse_size("1KB") == 1024
    assert parse_size("1.5MB") == 1572864


def test_audit_reports_budget_and_prohibited_paths(tmp_path: Path):
    (tmp_path / "app.py").write_text("ok")
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "app.pyc").write_bytes(b"x" * 8)

    total, entries, blocked = audit(tmp_path, budget=4, prohibited=("__pycache__", "*.pyc"), top=2)

    assert total == 10
    assert entries[0] == ("__pycache__/app.pyc", 8)
    assert "__pycache__" in blocked
    assert "__pycache__/app.pyc" in blocked
