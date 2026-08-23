import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ConsentCreate(BaseModel):
    tenant_id: uuid.UUID  # the hospital being granted access
    patient_id: uuid.UUID
    scope: list[str] = Field(min_length=1)
    purpose: str
    expires_at: datetime | None = None  # falls back to the tenant's consent_defaults if omitted


class ConsentOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    scope: list[str]
    purpose: str
    status: str
    granted_at: datetime
    expires_at: datetime
    revoked_at: datetime | None

    class Config:
        from_attributes = True


class ConsentCheckRequest(BaseModel):
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    scope: list[str] = Field(min_length=1)
    purpose: str


class ConsentCheckResponse(BaseModel):
    allowed: bool
    reason: str
    matched_grant_ids: list[uuid.UUID] = []
