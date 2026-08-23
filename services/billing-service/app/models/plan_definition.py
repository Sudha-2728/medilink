import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class PlanDefinition(Base):
    """What each plan tier means — usage limits per metric, per section 7a's
    "rate limits / plan tier limits tied to billing-service, not hardcoded per-
    service". Global, system-level config (no RLS): plan tiers are the same
    definitions across every tenant; a tenant's current tier is what varies (see
    StripeCustomer.plan_tier)."""

    __tablename__ = "plan_definitions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_tier: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    # e.g. {"reports_processed_per_month": 100, "requests_per_minute": 60}
    limits: Mapped[dict] = mapped_column(JSONB, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
