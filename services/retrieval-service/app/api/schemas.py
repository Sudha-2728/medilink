import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class IndexChunkRequest(BaseModel):
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    source_service: str
    resource_type: str
    resource_id: str
    text: str = Field(min_length=1)


class ChunkOut(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    source_service: str
    resource_type: str
    resource_id: str
    text: str
    created_at: datetime

    class Config:
        from_attributes = True


class SearchRequest(BaseModel):
    tenant_id: uuid.UUID
    patient_id: uuid.UUID
    query: str = Field(min_length=1)
    purpose: str
    top_k: int = Field(default=5, ge=1, le=50)


class SearchResultItem(BaseModel):
    chunk: ChunkOut
    similarity: float


class SearchResponse(BaseModel):
    results: list[SearchResultItem]
