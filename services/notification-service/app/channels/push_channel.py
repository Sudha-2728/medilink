"""Documented stub, same role as SelfHostedProvider in ai-orchestration-service.
Push delivery needs a real APNs/FCM account and device-token registration flow
that doesn't exist anywhere in this platform yet — selecting this channel today
raises a clear NotImplementedError rather than pretending to work."""

from app.channels.base import NotificationChannel


class PushChannel(NotificationChannel):
    def send(self, *, target: str, subject: str, body: str) -> dict:
        raise NotImplementedError("PushChannel is not implemented yet — no APNs/FCM integration exists")
