import pytest

from app.channels.base import ChannelDeliveryError
from app.channels.email_channel import EmailChannel
from app.channels.factory import get_channel
from app.channels.push_channel import PushChannel
from app.channels.webhook_channel import WebhookChannel


def test_email_channel_requires_smtp_config(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "smtp_host", None)
    with pytest.raises(ChannelDeliveryError):
        EmailChannel().send(target="a@b.com", subject="s", body="b")


def test_push_channel_is_a_documented_stub():
    with pytest.raises(NotImplementedError):
        PushChannel().send(target="device-token", subject="s", body="b")


def test_webhook_channel_wraps_transport_errors_as_delivery_error():
    with pytest.raises(ChannelDeliveryError):
        WebhookChannel().send(target="http://localhost:1/nonexistent", subject="s", body="b")


def test_factory_returns_correct_channel_types():
    assert isinstance(get_channel("email"), EmailChannel)
    assert isinstance(get_channel("webhook"), WebhookChannel)
    assert isinstance(get_channel("push"), PushChannel)


def test_factory_rejects_unknown_channel():
    with pytest.raises(ValueError):
        get_channel("carrier-pigeon")
