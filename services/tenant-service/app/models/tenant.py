import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Tenant(Base):
    """The tenant root record itself — not RLS-protected (it has no tenant_id column,
    it IS the tenant). Every other tenant-scoped table across every service points
    back to this id."""

    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    data_residency_region: Mapped[str] = mapped_column(String, nullable=False, default="us")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class TenantConfig(Base):
    """Dynamic per-tenant configuration (section 7a of the master prompt): AI provider
    override, consent policy defaults, feature flags, branding, rate limits. Fetched
    and cached (with TTL) by every other service on startup / via invalidation event —
    services never hardcode tenant-varying behavior.

    RLS-protected like any other tenant-scoped table, keyed on tenant_id."""

    __tablename__ = "tenant_configs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    # e.g. "ai_provider", "consent_defaults", "feature_flags", "branding", "rate_limits"
    config_key: Mapped[str] = mapped_column(String, nullable=False)
    config_value: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
