import io
from urllib.error import HTTPError
from unittest.mock import patch

from src.sdk.client import OrchestratorClient


class _Response:
    def __init__(self, body):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self._body


def _http_error(code):
    return HTTPError("https://example.test", code, "Bad Gateway", {}, io.BytesIO())


def test_get_retries_transient_failures_when_configured():
    client = OrchestratorClient("https://example.test", "token", retries=2)

    with patch("src.sdk.client.urlopen", side_effect=[_http_error(502), _Response(b'{"ok": true}')]) as urlopen:
        assert client.list_agents() == {"ok": True}

    assert urlopen.call_count == 2


def test_get_without_retries_returns_first_transient_failure():
    client = OrchestratorClient("https://example.test", "token")

    with patch("src.sdk.client.urlopen", side_effect=_http_error(503)) as urlopen:
        assert client.list_agents() == {"error": 503, "message": "Bad Gateway"}

    assert urlopen.call_count == 1


def test_post_does_not_retry_transient_failures():
    client = OrchestratorClient("https://example.test", "token", retries=2)

    with patch("src.sdk.client.urlopen", side_effect=_http_error(502)) as urlopen:
        assert client.register_agent("agent", "worker") == {"error": 502, "message": "Bad Gateway"}

    assert urlopen.call_count == 1
