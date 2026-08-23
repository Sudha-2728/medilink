"""Every outbound call to another backend service goes through here, always with a
service-to-service JWT obtained from identity-service first — no service in this
platform trusts a request without one, and this service is no exception when it
acts as the caller."""

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def get_service_token(target_service: str) -> str:
    resp = httpx.post(
        f"{settings.identity_service_url}/api/v1/auth/service-token",
        json={"source_service": "ai-orchestration-service", "target_service": target_service},
        timeout=3.0,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_document_bytes(tenant_id: str, document_id: str) -> tuple[bytes, str]:
    """Returns (bytes, content_type). Goes through document-service's own
    consent-gated download endpoint — the AI pipeline is not exempt from the
    consent-check gate just because it's a backend service."""
    token = get_service_token("document-service")
    resp = httpx.get(
        f"{settings.document_service_url}/api/v1/documents/{document_id}/download",
        params={"purpose": "ai_extraction", "tenant_id": tenant_id},
        headers={"Authorization": f"Bearer {token}"},
        timeout=10.0,
    )
    resp.raise_for_status()
    return resp.content, resp.headers.get("content-type", "application/octet-stream")


def write_clinical_fact(tenant_id: str, fact_type: str, payload: dict) -> dict:
    """Writes one AI-extracted fact to clinical-record-service. fact_type is
    "conditions", "medications", or "observations" — matching that service's
    resource-named endpoints. The caller (pipeline/extract.py) is responsible for
    setting source="ai-extracted" with full provenance; this client is a thin
    pass-through, not a place that could silently drop provenance fields."""
    token = get_service_token("clinical-record-service")
    resp = httpx.post(
        f"{settings.clinical_record_service_url}/api/v1/{fact_type}",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
        timeout=10.0,
    )
    resp.raise_for_status()
    return resp.json()


def index_fact_for_search(tenant_id: str, patient_id: str, resource_type: str, resource_id: str, text: str) -> None:
    """Best-effort: indexes a just-written fact into retrieval-service's semantic
    search. Failure here is logged and swallowed, same reasoning as the Kafka
    publish in document-service — losing an index entry is recoverable (a future
    backfill job can re-index), whereas failing an already-written clinical fact
    is not."""
    try:
        token = get_service_token("retrieval-service")
        resp = httpx.post(
            f"{settings.retrieval_service_url}/api/v1/index",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": tenant_id,
                "patient_id": patient_id,
                "source_service": "clinical-record-service",
                "resource_type": resource_type,
                "resource_id": resource_id,
                "text": text,
            },
            timeout=10.0,
        )
        resp.raise_for_status()
    except httpx.HTTPError:
        logger.warning("Failed to index fact %s for search — will not fail the extraction job", resource_id, exc_info=True)
