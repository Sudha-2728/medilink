import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AuditEventCreate(BaseModel):
    tenant_id: uuid.UUID
    actor_type: str = Field(pattern="^(user|service)$")
    actor_id: str
    event_type: str
    action: str = Field(pattern="^(create|read|update|delete|grant|revoke|login|check)$")
    resource_type: str | None = None
    resource_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    occurred_at: datetime | None = None


class AuditEventOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    actor_type: str
    actor_id: str
    event_type: str
    action: str
    resource_type: str | None
    resource_id: str | None
    metadata: dict[str, Any] = Field(validation_alias="metadata_", serialization_alias="metadata")
    occurred_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True
        populate_by_name = True
