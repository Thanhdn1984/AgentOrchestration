import pytest

from src.agent.identity import IdentityGroupRoleMapper


def test_role_mapping_uses_external_group_id_after_rename():
    mapper = IdentityGroupRoleMapper()
    mapper.add_mapping("grp-admins-123", "admin")

    renamed_group = {"external_id": "grp-admins-123", "display_name": "New Admins"}

    assert mapper.map_role(renamed_group) == "admin"


def test_missing_external_id_does_not_fall_back_to_display_name():
    mapper = IdentityGroupRoleMapper()
    mapper.add_mapping("grp-admins-123", "admin")

    spoofed_group = {"display_name": "Admins"}

    assert mapper.map_role(spoofed_group) is None


def test_duplicate_display_names_do_not_escalate_roles():
    mapper = IdentityGroupRoleMapper()
    mapper.add_mapping("grp-admins-123", "admin")
    mapper.add_mapping("grp-readers-456", "reader")

    spoofed_admin_name = {"external_id": "grp-readers-456", "display_name": "Admins"}

    assert mapper.map_role(spoofed_admin_name) == "reader"


def test_repair_flow_requires_admin_approval():
    mapper = IdentityGroupRoleMapper()
    mapper.add_mapping("grp-old", "admin")

    with pytest.raises(PermissionError):
        mapper.repair_mapping("grp-old", "grp-new", approved_by="", reason="IdP repair")

    assert mapper.map_role({"external_id": "grp-old", "display_name": "Admins"}) == "admin"
    assert mapper.map_role({"external_id": "grp-new", "display_name": "Admins"}) is None


def test_repair_flow_records_audit_metadata():
    mapper = IdentityGroupRoleMapper()
    mapper.add_mapping("grp-old", "admin")

    assert mapper.repair_mapping(
        "grp-old",
        "grp-new",
        approved_by="admin@example.com",
        reason="IdP external ID rotation",
    )

    assert mapper.map_role({"external_id": "grp-old", "display_name": "Admins"}) is None
    assert mapper.map_role({"external_id": "grp-new", "display_name": "Admins"}) == "admin"
    assert mapper.audit_log[-1]["approved_by"] == "admin@example.com"
    assert mapper.audit_log[-1]["reason"] == "IdP external ID rotation"
    assert mapper.audit_log[-1]["old_external_group_id"] == "grp-old"
    assert mapper.audit_log[-1]["new_external_group_id"] == "grp-new"
