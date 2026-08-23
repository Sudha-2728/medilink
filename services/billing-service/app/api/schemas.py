import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class CreateCustomerRequest(BaseModel):
    tenant_id: uuid.UUID
    tenant_name: str
    email: EmailStr


class StripeCustomerOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    stripe_customer_id: str
    stripe_subscription_id: str | None
    plan_tier: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PlanDefinitionUpsert(BaseModel):
    plan_tier: str
    limits: dict[str, Any]


class PlanDefinitionOut(BaseModel):
    plan_tier: str
    limits: dict[str, Any]
    updated_at: datetime

    class Config:
        from_attributes = True


class UsageRecordCreate(BaseModel):
    tenant_id: uuid.UUID
    metric_type: str
    quantity: int = Field(default=1, ge=1)
    source_service: str


class UsageRecordOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    metric_type: str
    quantity: int
    source_service: str
    recorded_at: datetime

    class Config:
        from_attributes = True


class UsageSummaryItem(BaseModel):
    metric_type: str
    total: int


class LimitCheckResponse(BaseModel):
    allowed: bool
    metric_type: str
    current_usage: int
    limit: int | None
    plan_tier: str
