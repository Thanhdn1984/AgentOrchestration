"""Authorization helpers for collaboration APIs."""

from dataclasses import dataclass
from typing import Iterable, Mapping

from fastapi import HTTPException, status


@dataclass(frozen=True)
class Principal:
    """Authenticated caller and current workspace memberships."""

    subject: str
    memberships: Mapping[str, str]
    active: bool = True
    token_workspace: str | None = None


_ROLE_RANK = {"viewer": 1, "editor": 2, "admin": 3, "owner": 4}


def require_workspace_role(
    principal: Principal | None,
    workspace_id: str,
    allowed_roles: Iterable[str],
) -> Principal:
    """Require a fresh principal with an allowed active role in workspace_id."""

    if principal is None or not principal.active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    if principal.token_workspace not in (None, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Token is scoped to another workspace")

    role = principal.memberships.get(workspace_id)
    if role is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace membership required")

    min_rank = min(_ROLE_RANK[r] for r in allowed_roles)
    if _ROLE_RANK.get(role, 0) < min_rank:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient workspace role")
    return principal
