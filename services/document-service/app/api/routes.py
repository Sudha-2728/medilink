import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import DocumentOut, DocumentVersionOut
from app.core.config import settings
from app.core.consent_gate import require_consent
from app.core.db import get_db, set_request_tenant
from app.core.events import publish_document_uploaded
from app.core.security import get_any_claims, get_current_claims, require_role
from app.core.storage import build_storage_key, download_bytes, upload_bytes
from app.models.document import Document, DocumentVersion

router = APIRouter()

_STAFF_ROLES = ("hospital_staff", "hospital_admin", "platform_admin")


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    patient_id: uuid.UUID = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    tenant_id = uuid.UUID(claims["tenant_id"])
    uploaded_by = uuid.UUID(claims["sub"])

    data = await file.read()
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds max upload size")

    set_request_tenant(db, str(tenant_id))
    document = Document(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        patient_id=patient_id,
        document_type=document_type,
        current_version=1,
        uploaded_by=uploaded_by,
    )
    db.add(document)
    db.flush()

    storage_key = build_storage_key(str(tenant_id), str(patient_id), str(document.id), 1, file.filename)
    upload_bytes(storage_key, data, file.content_type or "application/octet-stream")

    version = DocumentVersion(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        document_id=document.id,
        version=1,
        storage_key=storage_key,
        filename=file.filename,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(data),
        uploaded_by=uploaded_by,
    )
    db.add(version)
    db.commit()
    db.refresh(document)

    # Async trigger for the AI extraction pipeline (Phase C) — never a synchronous
    # call chain into OCR/LLM work, per the master prompt.
    publish_document_uploaded(str(tenant_id), str(patient_id), str(document.id), storage_key, document_type)

    return document


@router.post("/documents/{document_id}/versions", response_model=DocumentOut)
async def upload_new_version(
    document_id: uuid.UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(*_STAFF_ROLES)),
):
    tenant_id = claims["tenant_id"]
    uploaded_by = uuid.UUID(claims["sub"])
    set_request_tenant(db, tenant_id)

    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")

    data = await file.read()
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds max upload size")

    new_version_number = document.current_version + 1
    storage_key = build_storage_key(tenant_id, str(document.patient_id), str(document.id), new_version_number, file.filename)
    upload_bytes(storage_key, data, file.content_type or "application/octet-stream")

    version = DocumentVersion(
        id=uuid.uuid4(),
        tenant_id=document.tenant_id,
        document_id=document.id,
        version=new_version_number,
        storage_key=storage_key,
        filename=file.filename,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(data),
        uploaded_by=uploaded_by,
    )
    db.add(version)
    document.current_version = new_version_number
    document.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(document)

    publish_document_uploaded(tenant_id, str(document.patient_id), str(document.id), storage_key, document.document_type)

    return document


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    patient_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    require_consent(tenant_id, str(patient_id), scope=["documents"], purpose=purpose)
    set_request_tenant(db, tenant_id)
    rows = db.execute(select(Document).where(Document.patient_id == patient_id)).scalars().all()
    return rows


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    set_request_tenant(db, tenant_id)
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    require_consent(tenant_id, str(document.patient_id), scope=["documents"], purpose=purpose)
    return document


@router.get("/documents/{document_id}/versions", response_model=list[DocumentVersionOut])
def list_versions(
    document_id: uuid.UUID,
    purpose: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_current_claims),
):
    tenant_id = claims["tenant_id"]
    set_request_tenant(db, tenant_id)
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    require_consent(tenant_id, str(document.patient_id), scope=["documents"], purpose=purpose)

    rows = db.execute(
        select(DocumentVersion).where(DocumentVersion.document_id == document_id).order_by(DocumentVersion.version)
    ).scalars().all()
    return rows


@router.get("/documents/{document_id}/download")
def download_document(
    document_id: uuid.UUID,
    purpose: str = Query(...),
    version: int | None = Query(default=None),
    tenant_id_param: uuid.UUID | None = Query(default=None, alias="tenant_id"),
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    """Accepts either a user token (tenant_id from claims) or a service token
    (ai-orchestration-service fetching bytes to run extraction — tenant_id must be
    passed explicitly since a service token carries none). Either way, the same
    consent gate below still runs before any bytes are returned."""
    if claims.get("token_kind") == "service":
        if tenant_id_param is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "tenant_id is required for service-token requests")
        tenant_id = str(tenant_id_param)
    else:
        tenant_id = claims["tenant_id"]
    set_request_tenant(db, tenant_id)
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    require_consent(tenant_id, str(document.patient_id), scope=["documents"], purpose=purpose)

    target_version = version or document.current_version
    doc_version = db.execute(
        select(DocumentVersion).where(
            DocumentVersion.document_id == document_id, DocumentVersion.version == target_version
        )
    ).scalar_one_or_none()
    if doc_version is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Version not found")

    data = download_bytes(doc_version.storage_key)
    return Response(
        content=data,
        media_type=doc_version.content_type,
        headers={"Content-Disposition": f'attachment; filename="{doc_version.filename}"'},
    )
