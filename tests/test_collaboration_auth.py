import pytest
from fastapi import HTTPException

from src.api.auth import Principal
from src.api.collaboration import SavedView, SavedViewService


def service():
    svc = SavedViewService()
    svc.add(SavedView(id="view-1", workspace_id="ws-1", owner_id="owner"))
    return svc


def test_authorized_workspace_editor_can_share_saved_view():
    result = service().share_saved_view(
        "view-1",
        Principal(subject="u1", memberships={"ws-1": "editor"}, token_workspace="ws-1"),
        ["u2"],
    )
    assert result.shared_with == ("u2",)


@pytest.mark.parametrize(
    "principal, status_code",
    [
        (None, 401),
        (Principal(subject="stale", memberships={"ws-1": "admin"}, active=False), 401),
        (Principal(subject="revoked", memberships={}), 403),
        (Principal(subject="viewer", memberships={"ws-1": "viewer"}), 403),
        (Principal(subject="wrong-scope", memberships={"ws-1": "admin"}, token_workspace="ws-2"), 403),
    ],
)
def test_saved_view_share_requires_fresh_membership_and_editor_role(principal, status_code):
    with pytest.raises(HTTPException) as exc:
        service().share_saved_view("view-1", principal, ["u2"])
    assert exc.value.status_code == status_code
