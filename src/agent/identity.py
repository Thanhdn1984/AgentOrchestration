"""Identity group role mapping utilities."""

import time
from typing import Any, Dict, List, Optional


class IdentityGroupRoleMapper:
    """Maps immutable identity-provider group IDs to workspace roles.

    Display names are mutable and non-unique, so they must never grant roles.
    Missing/changed external IDs require an explicit administrator repair flow.
    """

    def __init__(self):
        self._mappings: Dict[str, str] = {}
        self.audit_log: List[Dict[str, Any]] = []

    def add_mapping(self, external_group_id: str, role: str) -> None:
        if not external_group_id:
            raise ValueError("external_group_id is required")
        self._mappings[external_group_id] = role

    def map_role(self, group: Dict[str, Any]) -> Optional[str]:
        external_group_id = group.get("external_id")
        if not external_group_id:
            return None
        return self._mappings.get(external_group_id)

    def repair_mapping(
        self,
        old_external_group_id: str,
        new_external_group_id: str,
        *,
        approved_by: str,
        reason: str,
    ) -> bool:
        if not approved_by:
            raise PermissionError("administrator approval is required")
        if not old_external_group_id or not new_external_group_id:
            raise ValueError("old and new external group IDs are required")
        if old_external_group_id not in self._mappings:
            return False

        role = self._mappings.pop(old_external_group_id)
        self._mappings[new_external_group_id] = role
        self.audit_log.append(
            {
                "action": "repair_group_role_mapping",
                "old_external_group_id": old_external_group_id,
                "new_external_group_id": new_external_group_id,
                "approved_by": approved_by,
                "reason": reason,
                "timestamp": time.time(),
            }
        )
        return True
