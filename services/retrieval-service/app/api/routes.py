import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import ChunkOut, IndexChunkRequest, SearchRequest, SearchResponse, SearchResultItem
from app.core.consent_gate import require_consent
from app.core.db import get_db, set_request_tenant
from app.core.security import get_any_claims, get_indexer_claims
from app.embeddings.factory import get_embedding_provider
from app.models.clinical_chunk import ClinicalChunk

router = APIRouter()


@router.post("/index", response_model=ChunkOut, status_code=status.HTTP_201_CREATED)
def index_chunk(
    payload: IndexChunkRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_indexer_claims),
):
    """Embeds and stores one chunk of clinical text. Restricted to
    ai-orchestration-service — this index is built from already-extracted,
    already-provenanced facts, not raw arbitrary input."""
    provider = get_embedding_provider()
    vector = provider.embed(payload.text)

    set_request_tenant(db, str(payload.tenant_id))
    chunk = ClinicalChunk(
        id=uuid.uuid4(),
        tenant_id=payload.tenant_id,
        patient_id=payload.patient_id,
        source_service=payload.source_service,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
        text=payload.text,
        embedding=vector,
    )
    db.add(chunk)
    db.commit()
    db.refresh(chunk)
    return chunk


@router.post("/search", response_model=SearchResponse)
def search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(get_any_claims),
):
    """ALWAYS filters through consent-service before running any query, per the
    master prompt — this runs before a single row of this tenant's pgvector table
    is touched, exactly like every other clinical-data read in this platform."""
    require_consent(str(payload.tenant_id), str(payload.patient_id), scope=["clinical_data"], purpose=payload.purpose)

    provider = get_embedding_provider()
    query_vector = provider.embed(payload.query)

    set_request_tenant(db, str(payload.tenant_id))
    distance = ClinicalChunk.embedding.cosine_distance(query_vector)
    stmt = (
        select(ClinicalChunk, distance.label("distance"))
        .where(ClinicalChunk.patient_id == payload.patient_id)
        .order_by(distance)
        .limit(payload.top_k)
    )
    rows = db.execute(stmt).all()

    results = [
        SearchResultItem(chunk=ChunkOut.model_validate(chunk), similarity=1.0 - distance_value)
        for chunk, distance_value in rows
    ]
    return SearchResponse(results=results)
