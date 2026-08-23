from app.channels.base import NotificationChannel
from app.channels.email_channel import EmailChannel
from app.channels.push_channel import PushChannel
from app.channels.webhook_channel import WebhookChannel

_CHANNELS: dict[str, type[NotificationChannel]] = {
    "email": EmailChannel,
    "webhook": WebhookChannel,
    "push": PushChannel,
}


def get_channel(name: str) -> NotificationChannel:
    channel_cls = _CHANNELS.get(name)
    if channel_cls is None:
        raise ValueError(f"Unknown notification channel: {name}")
    return channel_cls()
