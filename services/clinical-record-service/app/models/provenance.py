import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, declared_attr


class ProvenanceMixin:
    """Every AI-extracted clinical fact stored in this service MUST carry this
    provenance, per the master prompt's non-negotiable rule — no exceptions, no
    storing an extracted fact without it. `hospital_id` is deliberately the same
    value as `tenant_id` on these tables (the contributing hospital); it is kept as
    an explicit column because the master prompt names it as a required field in
    its own right, not merely an RLS implementation detail."""

    source: Mapped[str] = mapped_column(String, nullable=False)  # ai-extracted | clinician-verified
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    extracted_by_model: Mapped[str | None] = mapped_column(String, nullable=True)
    verified_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    hospital_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    @declared_attr
    def __table_args__(cls):
        return (
            CheckConstraint(
                "source IN ('ai-extracted', 'clinician-verified')",
                name=f"ck_{cls.__tablename__}_source",
            ),
        )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
