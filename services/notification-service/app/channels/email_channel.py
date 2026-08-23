"""Real SMTP implementation. Fails closed with a clear ChannelDeliveryError
rather than silently no-op'ing when SMTP isn't configured — same honest-failure
pattern as GeminiProvider and StripeConfigError."""

import smtplib
from email.mime.text import MIMEText

from app.channels.base import ChannelDeliveryError, NotificationChannel
from app.core.config import settings


class EmailChannel(NotificationChannel):
    def send(self, *, target: str, subject: str, body: str) -> dict:
        if not settings.smtp_host or not settings.smtp_from_address:
            raise ChannelDeliveryError(
                "SMTP is not configured (SMTP_HOST/SMTP_FROM_ADDRESS) — EmailChannel cannot send."
            )

        message = MIMEText(body)
        message["Subject"] = subject
        message["From"] = settings.smtp_from_address
        message["To"] = target

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_username and settings.smtp_password:
                    server.starttls()
                    server.login(settings.smtp_username, settings.smtp_password)
                server.sendmail(settings.smtp_from_address, [target], message.as_string())
        except (smtplib.SMTPException, OSError) as e:
            raise ChannelDeliveryError(f"SMTP delivery failed: {e}") from e

        return {"channel": "email", "target": target}
