"""Collaboration endpoints/services."""

from dataclasses import dataclass

from .auth import Principal, require_workspace_role


@dataclass(frozen=True)
class SavedView:
    id: str
    workspace_id: str
    owner_id: str
    shared_with: tuple[str, ...] = ()


class SavedViewService:
    """In-memory saved-view sharing service used by API handlers/tests."""

    def __init__(self):
        self._views: dict[str, SavedView] = {}

    def add(self, view: SavedView) -> None:
        self._views[view.id] = view

    def share_saved_view(self, view_id: str, principal: Principal | None, user_ids: list[str]) -> SavedView:
        view = self._views[view_id]
        require_workspace_role(principal, view.workspace_id, {"editor", "admin", "owner"})
        updated = SavedView(
            id=view.id,
            workspace_id=view.workspace_id,
            owner_id=view.owner_id,
            shared_with=tuple(dict.fromkeys((*view.shared_with, *user_ids))),
        )
        self._views[view_id] = updated
        return updated
