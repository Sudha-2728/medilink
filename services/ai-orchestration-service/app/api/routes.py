import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.api.schemas import (
    DocumentTypeSchemaCreate,
    DocumentTypeSchemaOut,
    ExtractionJobOut,
    PromptTemplateCreate,
    PromptTemplateOut,
    SystemConfigOut,
    SystemConfigUpsert,
)
from app.core.db import get_db, set_request_tenant
from app.core.security import get_current_claims, require_role
from app.models.document_type_schema import DocumentTypeSchema
from app.models.extraction_job import ExtractionJob
from app.models.prompt_template import PromptTemplate
from app.models.system_config import SystemConfig

router = APIRouter()

_ADMIN_ROLES = ("platform_admin",)
_STAFF_ROLES = ("hospital_staff", "hospital_admin", "platform_admin")


# ---------------------------------------------------------------------------
# Prompt templates — versioned, DB-editable, no code change needed to tune one
# ---------------------------------------------------------------------------


@router.post("/prompt-templates", response_model=PromptTemplateOut, status_code=status.HTTP_201_CREATED)
def create_prompt_template_version(
    payload: PromptTemplateCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_ADMIN_ROLES)),
):
    """Creates a new version of a named prompt and makes it the active one —
    older versions are kept (is_active=False) for audit/rollback, never deleted."""
    latest = db.execute(
        select(PromptTemplate).where(PromptTemplate.name == payload.name).order_by(PromptTemplate.version.desc())
    ).scalars().first()
    next_version = (latest.version + 1) if latest else 1

    db.execute(
        PromptTemplate.__table__.update().where(PromptTemplate.name == payload.name).values(is_active=False)
    )
    row = PromptTemplate(
        id=uuid.uuid4(), name=payload.name, version=next_version, template_text=payload.template_text, is_active=True
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/prompt-templates", response_model=list[PromptTemplateOut])
def list_prompt_templates(name: str, db: Session = Depends(get_db), claims: dict = Depends(require_role(*_ADMIN_ROLES))):
    rows = db.execute(
        select(PromptTemplate).where(PromptTemplate.name == name).order_by(PromptTemplate.version.desc())
    ).scalars().all()
    return rows


# ---------------------------------------------------------------------------
# Document type schemas — the supported-types list is data, not an enum
# ---------------------------------------------------------------------------


@router.put("/document-type-schemas", response_model=DocumentTypeSchemaOut)
def upsert_document_type_schema(
    payload: DocumentTypeSchemaCreate,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_ADMIN_ROLES)),
):
    stmt = (
        pg_insert(DocumentTypeSchema)
        .values(id=uuid.uuid4(), document_type=payload.document_type, json_schema=payload.json_schema, is_active=True)
        .on_conflict_do_update(index_elements=["document_type"], set_={"json_schema": payload.json_schema, "is_active": True})
        .returning(DocumentTypeSchema)
    )
    row = db.execute(stmt).scalar_one()
    db.commit()
    return row


@router.get("/document-type-schemas", response_model=list[DocumentTypeSchemaOut])
def list_document_type_schemas(db: Session = Depends(get_db), claims: dict = Depends(get_current_claims)):
    rows = db.execute(select(DocumentTypeSchema).where(DocumentTypeSchema.is_active.is_(True))).scalars().all()
    return rows


# ---------------------------------------------------------------------------
# System config — hot-reloadable, e.g. the review-confidence threshold
# ---------------------------------------------------------------------------


@router.put("/system-config", response_model=SystemConfigOut)
def upsert_system_config(
    payload: SystemConfigUpsert,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_ADMIN_ROLES)),
):
    stmt = (
        pg_insert(SystemConfig)
        .values(id=uuid.uuid4(), config_key=payload.config_key, config_value=payload.config_value)
        .on_conflict_do_update(index_elements=["config_key"], set_={"config_value": payload.config_value})
        .returning(SystemConfig)
    )
    row = db.execute(stmt).scalar_one()
    db.commit()
    return row


@router.get("/system-config/{config_key}", response_model=SystemConfigOut)
def get_system_config(config_key: str, db: Session = Depends(get_db), claims: dict = Depends(get_current_claims)):
    row = db.execute(select(SystemConfig).where(SystemConfig.config_key == config_key)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Config key not found")
    return row


# ---------------------------------------------------------------------------
# Extraction job status
# ---------------------------------------------------------------------------


@router.get("/jobs/{job_id}", response_model=ExtractionJobOut)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db), claims: dict = Depends(require_role(*_STAFF_ROLES))):
    set_request_tenant(db, claims["tenant_id"])
    job = db.get(ExtractionJob, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job


@router.get("/jobs", response_model=list[ExtractionJobOut])
def list_jobs(
    patient_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    set_request_tenant(db, claims["tenant_id"])
    rows = db.execute(select(ExtractionJob).where(ExtractionJob.patient_id == patient_id)).scalars().all()
    return rows
