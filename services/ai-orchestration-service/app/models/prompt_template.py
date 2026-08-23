import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class PromptTemplate(Base):
    """Extraction prompt templates, versioned and DB-stored per the master prompt
    (section 7b) — never a string literal baked into pipeline code. Multiple
    versions of the same template name can exist; only one is_active row per name
    is used by the pipeline at a time, so a prompt can be tuned/rolled back without
    a redeploy. This is system-level config: not tenant-scoped, no RLS — every
    tenant shares the same template catalog unless a future per-tenant override is
    added."""

    __tablename__ = "prompt_templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False, index=True)  # e.g. "condition_extraction"
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
