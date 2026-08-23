import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    name: str
    slug: str = Field(pattern="^[a-z0-9-]+$")
    data_residency_region: str = "us"


class TenantOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    data_residency_region: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TenantConfigUpsert(BaseModel):
    config_key: str
    config_value: dict[str, Any]


class TenantConfigOut(BaseModel):
    config_key: str
    config_value: dict[str, Any]
    updated_at: datetime

    class Config:
        from_attributes = True


DEFAULT_CONFIGS: dict[str, dict[str, Any]] = {
    "ai_provider": {"provider": "gemini"},
    "consent_defaults": {"default_expiry_days": 365, "required_purposes": ["treatment"]},
    "feature_flags": {"fhir_export_enabled": False, "ocr_enabled": True, "accepted_document_types": ["clinical_note", "lab_report"]},
    "branding": {"logo_url": None, "display_name": None},
    "rate_limits": {"plan_tier": "starter", "requests_per_minute": 60},
}
