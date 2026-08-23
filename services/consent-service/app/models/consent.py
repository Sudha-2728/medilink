import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ConsentGrant(Base):
    """A patient's grant of access to a hospital over some scope of clinical data,
    for a stated purpose, with an expiry. This table is the hard gate the master
    prompt requires every clinical-data read to pass through.

    tenant_id is the *granted* hospital (the tenant whose staff may access the
    data) — RLS scopes every query to the hospital doing the asking, exactly like
    every other tenant-scoped table on the platform."""

    __tablename__ = "consent_grants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    # data categories this grant covers, e.g. ["conditions", "medications", "observations"]
    scope: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    # e.g. "treatment", "billing", "research" — tenant's consent_defaults sets the
    # allowed/required purposes, this service does not hardcode the list.
    purpose: Mapped[str] = mapped_column(String, nullable=False)

    # active | revoked | expired — expired is also derived at query time from expires_at,
    # this column lets an explicit revoke short-circuit before natural expiry.
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")

    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
