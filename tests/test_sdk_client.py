import json
from io import BytesIO
from unittest.mock import patch

from src.sdk.client import OrchestratorClient


class FakeResponse:
    def __init__(self, status, body=b""):
        self.status = status
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self._body


def test_request_returns_empty_dict_for_204_no_content():
    client = OrchestratorClient(base_url="https://example.test", api_key="token")

    with patch("src.sdk.client.urlopen", return_value=FakeResponse(204, b"")):
        assert client._request("DELETE", "/agents/agent-1") == {}


def test_request_returns_empty_dict_for_empty_success_body():
    client = OrchestratorClient(base_url="https://example.test", api_key="token")

    with patch("src.sdk.client.urlopen", return_value=FakeResponse(200, b"")):
        assert client._request("POST", "/agents/agent-1/stop") == {}


def test_request_decodes_json_success_body():
    client = OrchestratorClient(base_url="https://example.test", api_key="token")
    payload = {"ok": True}

    with patch("src.sdk.client.urlopen", return_value=FakeResponse(200, json.dumps(payload).encode())):
        assert client._request("GET", "/agents") == payload
