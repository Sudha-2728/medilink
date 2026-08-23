import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Notification(Base):
    """One notification attempt. tenant_id + RLS like every other tenant-scoped
    table. Append-only in spirit: delivery attempts create rows, they don't
    mutate history — a retry would be a new row, not an update to this one."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint("channel IN ('email', 'webhook', 'push')", name="ck_notifications_channel"),
        CheckConstraint(
            "notification_type IN ('job_complete', 'review_needed', 'consent_expiring')",
            name="ck_notifications_type",
        ),
        CheckConstraint("status IN ('pending', 'sent', 'failed')", name="ck_notifications_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    # nullable: some notifications (e.g. "a document needs review") are a
    # tenant-wide/admin-inbox broadcast rather than addressed to one person.
    recipient_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)

    channel: Mapped[str] = mapped_column(String, nullable=False)  # email | webhook | push
    target: Mapped[str] = mapped_column(String, nullable=False)  # email address / webhook URL / device token
    notification_type: Mapped[str] = mapped_column(String, nullable=False)  # job_complete | review_needed | consent_expiring

    subject: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    provider_response: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
