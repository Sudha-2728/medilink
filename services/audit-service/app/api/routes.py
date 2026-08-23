import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import AuditEventCreate, AuditEventOut
from app.core.db import get_db, set_request_tenant
from app.core.security import get_service_claims, require_role
from app.models.audit_event import AuditEvent

router = APIRouter()


@router.post("/events", response_model=AuditEventOut, status_code=status.HTTP_201_CREATED)
def write_event(
    payload: AuditEventCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_service_claims),
):
    """Write-only, service-token-only. No other service is trusted to log audit
    events on behalf of a user directly — every write comes from a backend service
    describing what it just did."""
    set_request_tenant(db, str(payload.tenant_id))
    event = AuditEvent(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        actor_type=payload.actor_type,
        actor_id=payload.actor_id,
        event_type=payload.event_type,
        action=payload.action,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
        metadata_=payload.metadata,
        occurred_at=payload.occurred_at or datetime.now(timezone.utc),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/events", response_model=list[AuditEventOut])
def list_events(
    tenant_id: uuid.UUID,
    event_type: str | None = Query(default=None),
    resource_id: str | None = Query(default=None),
    limit: int = Query(default=100, le=1000),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role("hospital_admin", "platform_admin")),
):
    """Admin-only read. Reading the audit log is itself a privileged action — there
    is intentionally no general-purpose user-facing read endpoint."""
    set_request_tenant(db, str(tenant_id))
    stmt = select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)
    if event_type:
        stmt = stmt.where(AuditEvent.event_type == event_type)
    if resource_id:
        stmt = stmt.where(AuditEvent.resource_id == resource_id)
    stmt = stmt.order_by(AuditEvent.occurred_at.desc()).limit(limit)
    rows = db.execute(stmt).scalars().all()
    return rows
