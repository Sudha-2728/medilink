import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import NotificationCreate, NotificationOut
from app.channels.base import ChannelDeliveryError
from app.channels.factory import get_channel
from app.core.db import get_db, set_request_tenant
from app.core.security import get_any_claims, require_role
from app.models.notification import Notification

router = APIRouter()


@router.post("/notifications", response_model=NotificationOut, status_code=status.HTTP_201_CREATED)
def send_notification(
    payload: NotificationCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    """Dispatches immediately and records the outcome either way — a delivery
    failure (bad SMTP config, an unreachable webhook) is recorded as a failed
    row, never raised as an unhandled error back to the caller, since a
    notification failing to send should not fail the operation that triggered it
    (e.g. an extraction job completing)."""
    set_request_tenant(db, str(payload.tenant_id))

    notification = Notification(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        recipient_user_id=payload.recipient_user_id,
        channel=payload.channel,
        target=payload.target,
        notification_type=payload.notification_type,
        subject=payload.subject,
        body=payload.body,
        metadata_=payload.metadata,
        status="pending",
    )

    try:
        channel = get_channel(payload.channel)
        response = channel.send(target=payload.target, subject=payload.subject, body=payload.body)
        notification.status = "sent"
        notification.provider_response = response
        notification.sent_at = datetime.now(timezone.utc)
    except (ChannelDeliveryError, NotImplementedError) as e:
        notification.status = "failed"
        notification.error = str(e)

    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    tenant_id: uuid.UUID = Query(...),
    recipient_user_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role("hospital_staff", "hospital_admin", "platform_admin")),
):
    set_request_tenant(db, str(tenant_id))
    stmt = select(Notification).where(Notification.tenant_id == tenant_id)
    if recipient_user_id:
        stmt = stmt.where(Notification.recipient_user_id == recipient_user_id)
    stmt = stmt.order_by(Notification.created_at.desc())
    rows = db.execute(stmt).scalars().all()
    return rows


@router.get("/notifications/{notification_id}", response_model=NotificationOut)
def get_notification(
    notification_id: uuid.UUID,
    tenant_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role("hospital_staff", "hospital_admin", "platform_admin")),
):
    set_request_tenant(db, str(tenant_id))
    row = db.get(Notification, notification_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    return row
