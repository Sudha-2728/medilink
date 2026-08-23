import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class UsageRecord(Base):
    """One metered event, e.g. one report processed or one billable API call.
    tenant_id + RLS. Deliberately append-only in spirit (no update/verify
    endpoint) — usage summaries are computed by summing these rows, not by
    mutating a running counter, so the history is always auditable."""

    __tablename__ = "usage_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    metric_type: Mapped[str] = mapped_column(String, nullable=False, index=True)  # e.g. "reports_processed"
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_service: Mapped[str] = mapped_column(String, nullable=False)

    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
