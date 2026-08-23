import uuid

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.provenance import ProvenanceMixin


class Condition(ProvenanceMixin, Base):
    """FHIR Condition-shaped: a diagnosis/problem on the patient's record. The
    highest-stakes fact type in this service — always carries full provenance."""

    __tablename__ = "conditions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    encounter_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    code: Mapped[str] = mapped_column(String, nullable=False)  # ICD-10/SNOMED code
    display: Mapped[str] = mapped_column(String, nullable=False)
    clinical_status: Mapped[str] = mapped_column(String, nullable=False, default="active")
