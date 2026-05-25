import json
from urllib.error import HTTPError

import pytest

from src.sdk.client import OrchestratorClient


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self._body


def test_request_returns_empty_dict_for_204(monkeypatch):
    def fake_urlopen(req):
        assert req.method == "DELETE"
        return FakeResponse(204, b"")

    monkeypatch.setattr("src.sdk.client.urlopen", fake_urlopen)

    client = OrchestratorClient(base_url="https://example.test", api_key="token")
    assert client.delete_agent("agent-1") == {}


def test_request_returns_empty_dict_for_empty_json_body(monkeypatch):
    monkeypatch.setattr("src.sdk.client.urlopen", lambda req: FakeResponse(200, b""))

    client = OrchestratorClient(base_url="https://example.test", api_key="token")
    assert client.get_agent("agent-1") == {}


def test_request_still_decodes_json_response(monkeypatch):
    payload = {"status": "deleted"}
    monkeypatch.setattr(
        "src.sdk.client.urlopen",
        lambda req: FakeResponse(200, json.dumps(payload).encode()),
    )

    client = OrchestratorClient(base_url="https://example.test", api_key="token")
    assert client.delete_agent("agent-1") == payload
