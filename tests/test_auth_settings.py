import pytest
from fastapi import HTTPException

from src.api.auth_settings import (
    AuthSettingsService,
    REQUIRED_CONFIRMATION,
    require_sso_delete_authorization,
)


VALID_PRINCIPAL = {
    "id": "user-1",
    "roles": ["admin"],
    "scopes": ["auth_settings:write"],
}


@pytest.mark.parametrize("principal", [
    None,
    {"anonymous": True, "roles": ["admin"], "scopes": ["auth_settings:write"]},
    {"revoked": True, "roles": ["admin"], "scopes": ["auth_settings:write"]},
    {"stale": True, "roles": ["admin"], "scopes": ["auth_settings:write"]},
    {"roles": ["viewer"], "scopes": ["auth_settings:write"]},
    {"roles": ["admin"], "scopes": []},
])
def test_sso_mapping_delete_denies_invalid_principals(principal):
    service = AuthSettingsService()
    service.add_sso_mapping("saml-main", {"provider": "saml"})

    with pytest.raises(HTTPException):
        require_sso_delete_authorization(principal, REQUIRED_CONFIRMATION)
        service.delete_sso_mapping("saml-main")

    assert service.get_sso_mapping("saml-main") == {"provider": "saml"}


def test_sso_mapping_delete_requires_explicit_confirmation():
    service = AuthSettingsService()
    service.add_sso_mapping("saml-main")

    with pytest.raises(HTTPException) as exc:
        require_sso_delete_authorization(VALID_PRINCIPAL, "delete")
        service.delete_sso_mapping("saml-main")

    assert exc.value.status_code == 400
    assert service.get_sso_mapping("saml-main") == {}


def test_authorized_admin_can_delete_sso_mapping_with_confirmation():
    service = AuthSettingsService()
    service.add_sso_mapping("saml-main", {"provider": "saml"})

    require_sso_delete_authorization(VALID_PRINCIPAL, REQUIRED_CONFIRMATION)

    assert service.delete_sso_mapping("saml-main") is True
    assert service.get_sso_mapping("saml-main") is None
