import importlib.util
from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient

spec = importlib.util.spec_from_file_location(
    "api_middleware", Path(__file__).resolve().parents[1] / "src/api/middleware.py"
)
api_middleware = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api_middleware)
MethodGuardMiddleware = api_middleware.MethodGuardMiddleware


def create_test_app():
    app = FastAPI()
    app.add_middleware(MethodGuardMiddleware)

    @app.get("/ok")
    async def ok(request: Request):
        assert request.state.method_guard_checked is True
        return {"ok": True}

    @app.get("/boom")
    async def boom(request: Request):
        assert request.state.method_guard_checked is True
        raise RuntimeError("handler failed")

    return app


@pytest.mark.asyncio
async def test_method_guard_allows_normal_requests_and_clears_state():
    app = create_test_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/ok")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


@pytest.mark.asyncio
async def test_method_guard_blocks_trace_before_handler():
    app = create_test_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.request("TRACE", "/ok")
    assert response.status_code == 405
    assert response.headers["allow"] == "GET, POST, PUT, PATCH, DELETE, OPTIONS, HEAD"
    assert response.text == "Method Not Allowed"


@pytest.mark.asyncio
async def test_method_guard_clears_state_on_exception_path():
    app = create_test_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        with pytest.raises(BaseException):
            await client.get("/boom")
        response = await client.get("/ok")
    assert response.status_code == 200
