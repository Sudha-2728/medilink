"""Real HTTP webhook implementation — no external account/credential needed, so
unlike EmailChannel this one is actually verifiable end-to-end in this
environment against a real HTTP receiver."""

import httpx

from app.channels.base import ChannelDeliveryError, NotificationChannel
from app.core.config import settings


class WebhookChannel(NotificationChannel):
    def send(self, *, target: str, subject: str, body: str) -> dict:
        try:
            resp = httpx.post(
                target,
                json={"subject": subject, "body": body},
                timeout=settings.webhook_timeout_seconds,
            )
            resp.raise_for_status()
        except httpx.HTTPError as e:
            raise ChannelDeliveryError(f"Webhook delivery to {target} failed: {e}") from e

        return {"channel": "webhook", "target": target, "status_code": resp.status_code}
