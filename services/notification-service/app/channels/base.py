"""NotificationChannel interface — mirrors LLMProvider/EmbeddingProvider in the
other services. Dispatch code never calls smtplib/httpx/a push SDK directly; it
only ever talks to this interface, so adding a new channel or swapping how an
existing one is delivered never touches routes.py's dispatch logic."""

from abc import ABC, abstractmethod


class ChannelDeliveryError(Exception):
    """Raised on any failure to deliver — configuration gaps and transport
    failures alike. Callers record this as a failed Notification row rather than
    letting it become an unhandled 500, same pattern as StripeConfigError in
    billing-service."""


class NotificationChannel(ABC):
    @abstractmethod
    def send(self, *, target: str, subject: str, body: str) -> dict:
        """target is channel-specific: an email address, a webhook URL, or a
        push device token. Returns a small dict of provider-response details to
        store alongside the Notification row for audit; raises
        ChannelDeliveryError on failure."""
        raise NotImplementedError
