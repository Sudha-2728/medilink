import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def no_real_consent_service():
    with patch("app.core.consent_gate.require_consent", return_value=None):
        yield
