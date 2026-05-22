import pytest
from starlette.requests import Request
from starlette.responses import Response

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("api_middleware", Path("src/api/middleware.py"))
api_middleware = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api_middleware)
LoggingMiddleware = api_middleware.LoggingMiddleware
is_sse_request = api_middleware.is_sse_request
mark_sse_uncompressed = api_middleware.mark_sse_uncompressed


def make_request(accept="text/event-stream"):
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/events",
        "headers": [(b"accept", accept.encode())],
    })


def test_sse_accept_detected_with_parameters():
    assert is_sse_request(make_request("application/json, text/event-stream; charset=utf-8"))


def test_sse_response_disables_compression_headers():
    response = mark_sse_uncompressed(Response("ok"))
    assert response.headers["content-encoding"] == "identity"
    assert response.headers["x-accel-buffering"] == "no"
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["vary"] == "Accept"


@pytest.mark.asyncio
async def test_logging_middleware_marks_sse_response_uncompressed():
    middleware = LoggingMiddleware(app=None)

    async def call_next(request):
        return Response("stream")

    response = await middleware.dispatch(make_request(), call_next)
    assert response.headers["content-encoding"] == "identity"
    assert response.headers["x-accel-buffering"] == "no"


@pytest.mark.asyncio
async def test_logging_middleware_preserves_exception_path():
    middleware = LoggingMiddleware(app=None)

    async def call_next(request):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        await middleware.dispatch(make_request(), call_next)
