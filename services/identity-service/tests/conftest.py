import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def no_real_keycloak():
    """Unit tests never call real Keycloak or a real DB — dependent services are mocked."""
    with patch("app.core.keycloak_client.create_keycloak_user", return_value="mock-kc-id"), patch(
        "app.core.keycloak_client.verify_password", return_value={"access_token": "mock"}
    ):
        yield
