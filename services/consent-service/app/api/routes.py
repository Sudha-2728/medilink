import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import ConsentCheckRequest, ConsentCheckResponse, ConsentCreate, ConsentOut
from app.core.db import get_db, set_request_tenant
from app.core.security import get_any_claims, require_role
from app.core.tenant_config_client import get_consent_defaults
from app.models.consent import ConsentGrant

router = APIRouter()


@router.post("/consents", response_model=ConsentOut, status_code=status.HTTP_201_CREATED)
def create_consent(
    payload: ConsentCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role("patient", "hospital_admin", "platform_admin")),
):
    set_request_tenant(db, str(payload.tenant_id))

    expires_at = payload.expires_at
    if expires_at is None:
        defaults = get_consent_defaults(str(payload.tenant_id))
        expires_at = datetime.now(timezone.utc) + timedelta(days=defaults.get("default_expiry_days", 365))

    grant = ConsentGrant(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        patient_id=payload.patient_id,
        scope=payload.scope,
        purpose=payload.purpose,
        status="active",
        expires_at=expires_at,
    )
    db.add(grant)
    db.commit()
    db.refresh(grant)
    return grant


@router.post("/consents/{consent_id}/revoke", response_model=ConsentOut)
def revoke_consent(
    consent_id: uuid.UUID,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role("patient", "hospital_admin", "platform_admin")),
):
    set_request_tenant(db, claims.get("tenant_id"))
    grant = db.get(ConsentGrant, consent_id)
    if grant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Consent grant not found")

    grant.status = "revoked"
    grant.revoked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(grant)
    return grant


@router.get("/consents", response_model=list[ConsentOut])
def list_consents(
    patient_id: uuid.UUID,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    tenant_id = claims.get("tenant_id")
    set_request_tenant(db, tenant_id)
    rows = db.execute(select(ConsentGrant).where(ConsentGrant.patient_id == patient_id)).scalars().all()
    return rows


@router.post("/consents/check", response_model=ConsentCheckResponse)
def check_consent(
    payload: ConsentCheckRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    """The hard gate: every other service calls this before returning any patient
    clinical data. Requested scope must be fully covered by the union of active,
    unexpired, unrevoked grants for this (hospital tenant, patient, purpose)."""
    set_request_tenant(db, str(payload.tenant_id))

    now = datetime.now(timezone.utc)
    grants = db.execute(
        select(ConsentGrant).where(
            ConsentGrant.tenant_id == payload.tenant_id,
            ConsentGrant.patient_id == payload.patient_id,
            ConsentGrant.purpose == payload.purpose,
            ConsentGrant.status == "active",
            ConsentGrant.expires_at > now,
        )
    ).scalars().all()

    granted_scope: set[str] = set()
    for grant in grants:
        granted_scope.update(grant.scope)

    requested_scope = set(payload.scope)
    missing = requested_scope - granted_scope

    if not missing:
        return ConsentCheckResponse(allowed=True, reason="covered by active consent", matched_grant_ids=[g.id for g in grants])

    return ConsentCheckResponse(
        allowed=False,
        reason=f"no active consent covering: {', '.join(sorted(missing))}",
        matched_grant_ids=[g.id for g in grants],
    )
