import sys
import types

import pytest

routes = types.ModuleType("src.api.routes")
from fastapi import APIRouter
routes.router = APIRouter()
sys.modules.setdefault("src.api.routes", routes)

from src.api.server import _normalize_trusted_hosts


def test_trusted_hosts_normalizes_case_trailing_dot_and_idna():
    hosts = _normalize_trusted_hosts([
        "Example.COM.",
        "xn--e1afmkfd.xn--p1ai.",
        "*.Service.INTERNAL.",
    ])

    assert hosts == ["example.com", "пример.рф", "*.service.internal"]


def test_trusted_hosts_rejects_empty_and_percent_encoded_hosts():
    with pytest.raises(ValueError):
        _normalize_trusted_hosts(["", "example.com"])

    with pytest.raises(ValueError):
        _normalize_trusted_hosts(["%65xample.com"])


def test_trusted_host_middleware_uses_canonical_allowlist(monkeypatch):
    monkeypatch.setenv("TRUSTED_HOSTS", "Example.COM.,*.Service.INTERNAL.")

    from src.api.server import TrustedHostMiddleware, create_app

    app = create_app()
    middleware = next(item for item in app.user_middleware if item.cls is TrustedHostMiddleware)

    assert middleware.options["allowed_hosts"] == ["example.com", "*.service.internal"]
