"""Regression tests for CLI argument parsing."""

import pytest

from src.cli import main


def test_cli_rejects_unsupported_output_mode(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        ["agent-orchestrator", "--output", "xml", "status"],
    )

    with pytest.raises(SystemExit) as excinfo:
        main.cli()

    assert excinfo.value.code == 2
    err = capsys.readouterr().err
    assert "invalid choice: 'xml'" in err
    assert "text" in err
    assert "json" in err


def test_cli_accepts_supported_output_mode(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        ["agent-orchestrator", "--output", "json", "status"],
    )

    main.cli()

    assert "Checking agent status..." in capsys.readouterr().out
