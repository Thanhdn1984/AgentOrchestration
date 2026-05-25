"""Auth settings helpers."""

from typing import Dict, Iterable, Optional

from fastapi import HTTPException, status


REQUIRED_DELETE_SCOPE = "auth_settings:write"
REQUIRED_CONFIRMATION = "delete-sso-mapping"


class AuthSettingsService:
    """In-memory auth settings service with guarded SSO mapping deletion."""

    def __init__(self):
        self._sso_mappings: Dict[str, Dict] = {}

    def add_sso_mapping(self, mapping_id: str, mapping: Optional[Dict] = None):
        self._sso_mappings[mapping_id] = mapping or {}

    def get_sso_mapping(self, mapping_id: str) -> Optional[Dict]:
        return self._sso_mappings.get(mapping_id)

    def delete_sso_mapping(self, mapping_id: str) -> bool:
        return self._sso_mappings.pop(mapping_id, None) is not None


def _has_scope(principal: Dict, required_scope: str) -> bool:
    scopes = principal.get("scopes", [])
    if isinstance(scopes, str):
        scopes = scopes.split()
    return required_scope in set(scopes)


def _has_role(principal: Dict, roles: Iterable[str]) -> bool:
    principal_roles = principal.get("roles", [])
    if isinstance(principal_roles, str):
        principal_roles = [principal_roles]
    return bool(set(principal_roles).intersection(set(roles)))


def require_sso_delete_authorization(principal: Optional[Dict], confirmation: str):
    """Fail closed before deleting SSO mappings."""

    if not principal or principal.get("anonymous"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Authentication required")
    if principal.get("revoked"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Principal revoked")
    if principal.get("stale"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Fresh authentication required")
    if confirmation != REQUIRED_CONFIRMATION:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="SSO mapping deletion confirmation required")
    if not _has_scope(principal, REQUIRED_DELETE_SCOPE):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Missing auth settings write scope")
    if not _has_role(principal, {"owner", "admin"}):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Insufficient workspace role")
