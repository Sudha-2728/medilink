import uuid

from sqlalchemy import Float, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.provenance import ProvenanceMixin


class Observation(ProvenanceMixin, Base):
    """FHIR Observation-shaped: labs, vitals, and other measurements."""

    __tablename__ = "observations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    encounter_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    code: Mapped[str] = mapped_column(String, nullable=False)  # LOINC code
    display: Mapped[str] = mapped_column(String, nullable=False)
    value_quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    value_unit: Mapped[str | None] = mapped_column(String, nullable=True)
    value_string: Mapped[str | None] = mapped_column(String, nullable=True)
