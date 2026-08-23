import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class PromptTemplateCreate(BaseModel):
    name: str
    template_text: str


class PromptTemplateOut(BaseModel):
    id: uuid.UUID
    name: str
    version: int
    template_text: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentTypeSchemaCreate(BaseModel):
    document_type: str
    json_schema: dict[str, Any]


class DocumentTypeSchemaOut(BaseModel):
    id: uuid.UUID
    document_type: str
    json_schema: dict[str, Any]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class SystemConfigUpsert(BaseModel):
    config_key: str
    config_value: dict[str, Any]


class SystemConfigOut(BaseModel):
    config_key: str
    config_value: dict[str, Any]
    updated_at: datetime

    class Config:
        from_attributes = True


class ExtractionJobOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    document_id: uuid.UUID
    patient_id: uuid.UUID
    document_type: str
    status: str
    confidence_threshold_used: float | None
    extracted_fact_ids: dict[str, Any]
    error: str | None
    created_at: datetime
    completed_at: datetime | None

    class Config:
        from_attributes = True
