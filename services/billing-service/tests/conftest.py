import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def no_real_tenant_service():
    with patch("app.core.tenant_config_client.push_rate_limits", return_value=None):
        yield
