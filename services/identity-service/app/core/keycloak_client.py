"""Thin wrapper around python-keycloak. All Keycloak interaction for the whole
platform goes through identity-service — no other service talks to Keycloak directly."""

from keycloak import KeycloakOpenID, KeycloakAdmin

from app.core.config import settings


def get_openid_client() -> KeycloakOpenID:
    return KeycloakOpenID(
        server_url=settings.keycloak_server_url,
        client_id=settings.keycloak_client_id,
        realm_name=settings.keycloak_realm,
        client_secret_key=settings.keycloak_client_secret,
    )


def get_admin_client() -> KeycloakAdmin:
    return KeycloakAdmin(
        server_url=settings.keycloak_server_url,
        username=settings.keycloak_admin_username,
        password=settings.keycloak_admin_password,
        realm_name=settings.keycloak_realm,
        user_realm_name="master",
        verify=True,
    )


def verify_password(username: str, password: str) -> dict:
    """Returns the Keycloak token response on success; raises on invalid credentials."""
    client = get_openid_client()
    return client.token(username, password)


def create_keycloak_user(email: str, password: str, tenant_id: str, first_name: str, last_name: str) -> str:
    """first_name/last_name are required here because Keycloak's default user profile
    marks them as required attributes — omitting them leaves the account stuck in an
    incomplete state that fails password-grant login with "Account is not fully set up"."""
    admin = get_admin_client()
    user_id = admin.create_user(
        {
            "email": email,
            "username": email,
            "enabled": True,
            "emailVerified": True,
            "firstName": first_name,
            "lastName": last_name,
            "credentials": [{"type": "password", "value": password, "temporary": False}],
            "attributes": {"tenant_id": [tenant_id]},
        }
    )
    return user_id
