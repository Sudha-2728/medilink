import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.api.schemas import (
    CreateCustomerRequest,
    LimitCheckResponse,
    PlanDefinitionOut,
    PlanDefinitionUpsert,
    StripeCustomerOut,
    UsageRecordCreate,
    UsageRecordOut,
    UsageSummaryItem,
)
from app.core.db import get_db, set_request_tenant
from app.core.security import get_any_claims, require_role
from app.core.stripe_client import create_customer
from app.core.tenant_config_client import push_rate_limits
from app.models.plan_definition import PlanDefinition
from app.models.stripe_customer import StripeCustomer
from app.models.usage_record import UsageRecord

router = APIRouter()

_ADMIN_ROLES = ("hospital_admin", "platform_admin")


# ---------------------------------------------------------------------------
# Stripe customers / subscriptions
# ---------------------------------------------------------------------------


@router.post("/billing/customers", response_model=StripeCustomerOut, status_code=status.HTTP_201_CREATED)
def create_billing_customer(
    payload: CreateCustomerRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_ADMIN_ROLES)),
):
    stripe_customer_id = create_customer(str(payload.tenant_id), payload.tenant_name, payload.email)

    set_request_tenant(db, str(payload.tenant_id))
    row = StripeCustomer(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        stripe_customer_id=stripe_customer_id,
        plan_tier="starter",
        status="active",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/billing/customers/{tenant_id}", response_model=StripeCustomerOut)
def get_billing_customer(tenant_id: uuid.UUID, db: Session = Depends(get_db), claims: dict = Depends(require_role(*_ADMIN_ROLES))):
    set_request_tenant(db, str(tenant_id))
    row = db.execute(select(StripeCustomer).where(StripeCustomer.tenant_id == tenant_id)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No billing customer for this tenant")
    return row


@router.post("/billing/webhook", status_code=status.HTTP_200_OK)
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """No JWT here — Stripe signs the payload itself with STRIPE_WEBHOOK_SECRET,
    verified in stripe_client.construct_webhook_event. On a subscription update,
    pushes the new plan tier's rate limits into tenant-service so every other
    service picks it up without calling billing-service directly."""
    from app.core.stripe_client import construct_webhook_event

    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    event = construct_webhook_event(payload, sig_header)

    if event["type"] in ("customer.subscription.updated", "customer.subscription.created"):
        sub = event["data"]["object"]
        tenant_id = sub.get("metadata", {}).get("tenant_id")
        if tenant_id:
            set_request_tenant(db, tenant_id)
            row = db.execute(select(StripeCustomer).where(StripeCustomer.tenant_id == uuid.UUID(tenant_id))).scalar_one_or_none()
            if row:
                row.stripe_subscription_id = sub["id"]
                row.status = sub["status"]
                db.commit()

                plan = db.execute(select(PlanDefinition).where(PlanDefinition.plan_tier == row.plan_tier)).scalar_one_or_none()
                if plan:
                    push_rate_limits(tenant_id, row.plan_tier, plan.limits)

    return {"received": True}


# ---------------------------------------------------------------------------
# Plan definitions — usage limits per tier, tied to billing-service (7a)
# ---------------------------------------------------------------------------


@router.put("/plans", response_model=PlanDefinitionOut)
def upsert_plan(payload: PlanDefinitionUpsert, db: Session = Depends(get_db), claims: dict = Depends(require_role("platform_admin"))):
    stmt = (
        pg_insert(PlanDefinition)
        .values(id=uuid.uuid4(), plan_tier=payload.plan_tier, limits=payload.limits)
        .on_conflict_do_update(index_elements=["plan_tier"], set_={"limits": payload.limits})
        .returning(PlanDefinition)
    )
    row = db.execute(stmt).scalar_one()
    db.commit()
    return row


@router.get("/plans/{plan_tier}", response_model=PlanDefinitionOut)
def get_plan(plan_tier: str, db: Session = Depends(get_db), claims: dict = Depends(get_any_claims)):
    row = db.execute(select(PlanDefinition).where(PlanDefinition.plan_tier == plan_tier)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan tier not found")
    return row


# ---------------------------------------------------------------------------
# Usage metering and plan enforcement
# ---------------------------------------------------------------------------


@router.post("/usage/record", response_model=UsageRecordOut, status_code=status.HTTP_201_CREATED)
def record_usage(payload: UsageRecordCreate, db: Session = Depends(get_db), claims: dict = Depends(get_any_claims)):
    set_request_tenant(db, str(payload.tenant_id))
    row = UsageRecord(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        metric_type=payload.metric_type,
        quantity=payload.quantity,
        source_service=payload.source_service,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/usage/summary", response_model=list[UsageSummaryItem])
def usage_summary(
    tenant_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    set_request_tenant(db, str(tenant_id))
    now = datetime.now(timezone.utc)
    period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rows = db.execute(
        select(UsageRecord.metric_type, func.sum(UsageRecord.quantity))
        .where(UsageRecord.tenant_id == tenant_id, UsageRecord.recorded_at >= period_start)
        .group_by(UsageRecord.metric_type)
    ).all()
    return [UsageSummaryItem(metric_type=metric_type, total=int(total)) for metric_type, total in rows]


@router.get("/usage/check-limit", response_model=LimitCheckResponse)
def check_limit(
    tenant_id: uuid.UUID = Query(...),
    metric_type: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    """Plan enforcement: sums this tenant's current-month usage for metric_type
    and compares it to their plan tier's limit. Callers (e.g. api-gateway, before
    letting a billable operation through) treat allowed=false as a hard stop."""
    set_request_tenant(db, str(tenant_id))
    customer = db.execute(select(StripeCustomer).where(StripeCustomer.tenant_id == tenant_id)).scalar_one_or_none()
    plan_tier = customer.plan_tier if customer else "starter"

    plan = db.execute(select(PlanDefinition).where(PlanDefinition.plan_tier == plan_tier)).scalar_one_or_none()
    limit_key = f"{metric_type}_per_month"
    limit = plan.limits.get(limit_key) if plan else None

    now = datetime.now(timezone.utc)
    period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    current = db.execute(
        select(func.coalesce(func.sum(UsageRecord.quantity), 0)).where(
            UsageRecord.tenant_id == tenant_id,
            UsageRecord.metric_type == metric_type,
            UsageRecord.recorded_at >= period_start,
        )
    ).scalar_one()

    allowed = limit is None or current < limit
    return LimitCheckResponse(allowed=allowed, metric_type=metric_type, current_usage=int(current), limit=limit, plan_tier=plan_tier)
