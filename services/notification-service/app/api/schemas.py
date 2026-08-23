import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class NotificationCreate(BaseModel):
    tenant_id: uuid.UUID
    recipient_user_id: uuid.UUID | None = None
    channel: str = Field(pattern="^(email|webhook|push)$")
    target: str  # email address / webhook URL / device token
    notification_type: str = Field(pattern="^(job_complete|review_needed|consent_expiring)$")
    subject: str
    body: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    recipient_user_id: uuid.UUID | None
    channel: str
    target: str
    notification_type: str
    subject: str
    body: str
    metadata: dict[str, Any] = Field(validation_alias="metadata_", serialization_alias="metadata")
    status: str
    provider_response: dict[str, Any]
    error: str | None
    created_at: datetime
    sent_at: datetime | None

    class Config:
        from_attributes = True
        populate_by_name = True
