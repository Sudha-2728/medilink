import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class StripeCustomer(Base):
    """One row per tenant's Stripe relationship. tenant_id + RLS like every other
    tenant-scoped table — billing data is exactly as sensitive as clinical data
    from an isolation standpoint, even though its content is financial, not
    medical."""

    __tablename__ = "stripe_customers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, unique=True, index=True)

    stripe_customer_id: Mapped[str] = mapped_column(String, nullable=False)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String, nullable=True)
    plan_tier: Mapped[str] = mapped_column(String, nullable=False, default="starter")
    # active | past_due | canceled | incomplete — mirrors Stripe subscription status
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
