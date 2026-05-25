import pytest

from src.api import routes


def setup_function():
    routes.runs.clear()


def headers(workspace="ws-a", role="owner"):
    return {
        "Authorization": "Bearer test-token",
        "X-Workspace-Id": workspace,
        "X-Active-Role": role,
    }


def test_run_status_allows_owner_scope():
    scope = {"workspace_id": "ws-a", "role": "owner"}
    run_id = routes.runs.setdefault(
        "11111111-1111-4111-8111-111111111111",
        {"id": "11111111-1111-4111-8111-111111111111", "status": "queued", **scope},
    )["id"]

    run = routes._owned_run(run_id, scope)

    assert run["status"] == "queued"


def test_run_status_rejects_cross_workspace_before_lookup():
    run_id = "11111111-1111-4111-8111-111111111111"
    routes.runs[run_id] = {"id": run_id, "status": "queued", "workspace_id": "ws-a", "role": "owner"}

    with pytest.raises(routes.HTTPException) as exc:
        routes._owned_run(run_id, {"workspace_id": "ws-b", "role": "owner"})

    assert exc.value.status_code == 403


def test_run_status_rejects_malformed_id():
    with pytest.raises(routes.HTTPException) as exc:
        routes._owned_run("not-a-uuid", {"workspace_id": "ws-a", "role": "owner"})

    assert exc.value.status_code == 400
