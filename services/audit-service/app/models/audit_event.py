import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AuditEvent(Base):
    """Immutable append-only audit log entry. There is no update/delete path in the
    API, and the DB itself enforces this — see the alembic migration's rules
    blocking UPDATE/DELETE at the table level, so even a bug in application code
    cannot silently mutate or erase history."""

    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    # "user" | "service"
    actor_type: Mapped[str] = mapped_column(String, nullable=False)
    # user id (uuid string) or service name (e.g. "document-service")
    actor_id: Mapped[str] = mapped_column(String, nullable=False)

    # e.g. "consent.granted", "consent.revoked", "clinical_record.read", "user.login"
    event_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    # e.g. "create", "read", "update", "delete", "revoke"
    action: Mapped[str] = mapped_column(String, nullable=False)

    resource_type: Mapped[str | None] = mapped_column(String, nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String, nullable=True)

    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
