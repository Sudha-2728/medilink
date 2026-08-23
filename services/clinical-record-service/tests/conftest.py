import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def no_real_dependent_services():
    """Unit tests never call the real consent-service or identity-service."""
    with patch("app.core.consent_gate.require_consent", return_value=None):
        yield
