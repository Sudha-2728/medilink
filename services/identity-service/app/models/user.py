import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class User(Base):
    """Identity record for a patient or hospital staff member.

    Row-Level Security is enforced at the DB level (see alembic migration
    0001_create_users.py) — this model never needs to add a WHERE tenant_id=...
    clause manually because the session-level `app.current_tenant_id` GUC does it.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    keycloak_id: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String, nullable=False, index=True)

    # patient | hospital_staff | hospital_admin | platform_admin
    user_type: Mapped[str] = mapped_column(String, nullable=False)
    # RBAC role name; fine-grained ABAC attributes live in `attributes`
    role: Mapped[str] = mapped_column(String, nullable=False, default="member")
    attributes: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
