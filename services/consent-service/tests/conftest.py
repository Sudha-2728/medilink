import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def no_real_tenant_service():
    """Unit tests never call the real tenant-service — it's mocked, per the master
    prompt's rule to mock dependent services in unit/integration tests."""
    with patch(
        "app.core.tenant_config_client.get_consent_defaults",
        return_value={"default_expiry_days": 365, "required_purposes": ["treatment"]},
    ):
        yield
