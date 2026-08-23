import uuid
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import settings
from app.core.db import Base


class ClinicalChunk(Base):
    """One embedded, searchable chunk of clinical text — indexed from a fact
    written in clinical-record-service (or, in principle, any other source of
    patient text). tenant_id + RLS like every other tenant-scoped table: semantic
    search must never be able to surface one hospital's data through another
    hospital's query, any more than a direct read could."""

    __tablename__ = "clinical_chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    source_service: Mapped[str] = mapped_column(String, nullable=False)  # e.g. "clinical-record-service"
    resource_type: Mapped[str] = mapped_column(String, nullable=False)  # e.g. "condition"
    resource_id: Mapped[str] = mapped_column(String, nullable=False)

    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dimensions), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
