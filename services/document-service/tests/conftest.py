import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def no_real_dependent_services():
    """Unit tests never touch real consent-service, MinIO, or Kafka."""
    with patch("app.core.consent_gate.require_consent", return_value=None), patch(
        "app.core.storage.upload_bytes", return_value=None
    ), patch("app.core.storage.download_bytes", return_value=b"fake-bytes"), patch(
        "app.core.events.publish_document_uploaded", return_value=None
    ):
        yield
