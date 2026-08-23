import pytest

from app.core.stripe_client import StripeConfigError, create_customer, construct_webhook_event


def test_create_customer_requires_api_key(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "stripe_api_key", None)
    with pytest.raises(StripeConfigError):
        create_customer("tenant-1", "Test Hospital", "admin@test.com")


def test_webhook_requires_signing_secret(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "stripe_webhook_secret", None)
    with pytest.raises(StripeConfigError):
        construct_webhook_event(b"{}", "sig")
