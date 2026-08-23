import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator


class PatientCreate(BaseModel):
    identity_user_id: uuid.UUID
    given_name: str
    family_name: str
    birth_date: date | None = None
    gender: str | None = None


class PatientOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    identity_user_id: uuid.UUID
    given_name: str
    family_name: str
    birth_date: date | None
    gender: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class EncounterCreate(BaseModel):
    patient_id: uuid.UUID
    encounter_class: str
    status: str = "finished"
    period_start: datetime
    period_end: datetime | None = None


class EncounterOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    status: str
    encounter_class: str
    period_start: datetime
    period_end: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class ProvenanceCreate(BaseModel):
    """Shared provenance input, validated identically for conditions, medications,
    and observations: an ai-extracted fact must never arrive pre-verified — only the
    dedicated /verify endpoint (a clinician action) can set that status, per the
    master prompt's "do not auto-merge AI-extracted data as verified" rule."""

    source: str = Field(pattern="^(ai-extracted|clinician-verified)$")
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    extracted_by_model: str | None = None
    # Only used (and required) when the caller is ai-orchestration-service's
    # pipeline via a service token, which carries no tenant_id claim of its own.
    # A staff user's tenant always comes from their own JWT and ignores this field.
    tenant_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _enforce_provenance_rules(self):
        if self.source == "ai-extracted" and self.extracted_by_model is None:
            raise ValueError("extracted_by_model is required when source is ai-extracted")
        if self.source == "clinician-verified" and self.confidence_score is not None:
            raise ValueError("clinician-verified facts should not carry an AI confidence_score")
        return self


class ConditionCreate(ProvenanceCreate):
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None = None
    code: str
    display: str
    clinical_status: str = "active"


class ConditionOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None
    code: str
    display: str
    clinical_status: str
    source: str
    confidence_score: float | None
    extracted_by_model: str | None
    verified_by: uuid.UUID | None
    hospital_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


class MedicationCreate(ProvenanceCreate):
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None = None
    code: str
    display: str
    dosage_text: str | None = None
    status: str = "active"


class MedicationOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None
    code: str
    display: str
    dosage_text: str | None
    status: str
    source: str
    confidence_score: float | None
    extracted_by_model: str | None
    verified_by: uuid.UUID | None
    hospital_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


class ObservationCreate(ProvenanceCreate):
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None = None
    code: str
    display: str
    value_quantity: float | None = None
    value_unit: str | None = None
    value_string: str | None = None


class ObservationOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None
    code: str
    display: str
    value_quantity: float | None
    value_unit: str | None
    value_string: str | None
    source: str
    confidence_score: float | None
    extracted_by_model: str | None
    verified_by: uuid.UUID | None
    hospital_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True
