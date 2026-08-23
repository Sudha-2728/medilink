import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.api.schemas import DEFAULT_CONFIGS, TenantConfigOut, TenantConfigUpsert, TenantCreate, TenantOut
from app.core.db import get_db, set_request_tenant
from app.core.security import get_staff_or_billing_claims
from app.models.tenant import Tenant, TenantConfig

router = APIRouter()


@router.post("/tenants", response_model=TenantOut, status_code=status.HTTP_201_CREATED)
def create_tenant(payload: TenantCreate, db: Session = Depends(get_db)):
    """Provisions a new hospital tenant plus its default config rows (section 7a
    defaults) — a new tenant should be usable immediately with sane defaults,
    tunable later without any redeploy."""
    existing = db.execute(select(Tenant).where(Tenant.slug == payload.slug)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Tenant slug already exists")

    tenant = Tenant(
        id=uuid.uuid4(),
        name=payload.name,
        slug=payload.slug,
        data_residency_region=payload.data_residency_region,
    )
    db.add(tenant)
    db.flush()

    set_request_tenant(db, str(tenant.id))
    for key, value in DEFAULT_CONFIGS.items():
        db.add(TenantConfig(id=uuid.uuid4(), tenant_id=tenant.id, config_key=key, config_value=value))

    db.commit()
    db.refresh(tenant)
    return tenant


@router.get("/tenants/{tenant_id}", response_model=TenantOut)
def get_tenant(tenant_id: uuid.UUID, db: Session = Depends(get_db)):
    tenant = db.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant not found")
    return tenant


@router.get("/tenants/{tenant_id}/config", response_model=list[TenantConfigOut])
def list_tenant_config(tenant_id: uuid.UUID, db: Session = Depends(get_db)):
    """Every other service calls this on startup and caches the result with a TTL
    (section 7d) — no service reads this table directly."""
    set_request_tenant(db, str(tenant_id))
    rows = db.execute(select(TenantConfig).where(TenantConfig.tenant_id == tenant_id)).scalars().all()
    return rows


@router.get("/tenants/{tenant_id}/config/{config_key}", response_model=TenantConfigOut)
def get_tenant_config_key(tenant_id: uuid.UUID, config_key: str, db: Session = Depends(get_db)):
    set_request_tenant(db, str(tenant_id))
    row = db.execute(
        select(TenantConfig).where(TenantConfig.tenant_id == tenant_id, TenantConfig.config_key == config_key)
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Config key not found")
    return row


@router.put("/tenants/{tenant_id}/config", response_model=TenantConfigOut)
def upsert_tenant_config(
    tenant_id: uuid.UUID,
    payload: TenantConfigUpsert,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_staff_or_billing_claims),
):
    """Admin (or billing-service specifically, pushing a plan-driven rate-limit
    change) only. Callers should also emit a cache-invalidation event on the bus
    so services holding a cached copy refresh before the TTL expires."""
    set_request_tenant(db, str(tenant_id))
    stmt = (
        pg_insert(TenantConfig)
        .values(id=uuid.uuid4(), tenant_id=tenant_id, config_key=payload.config_key, config_value=payload.config_value)
        .on_conflict_do_update(
            index_elements=["tenant_id", "config_key"],
            set_={"config_value": payload.config_value},
        )
        .returning(TenantConfig)
    )
    row = db.execute(stmt).scalar_one()
    db.commit()
    return row
