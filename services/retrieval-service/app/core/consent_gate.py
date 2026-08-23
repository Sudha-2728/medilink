"""ALWAYS filters through consent-service before running any query, per the master
prompt's explicit instruction for this service (section 2.8) — semantic search
over a patient's clinical data is exactly as sensitive as a direct structured
read, so it gets the same hard gate as clinical-record-service and
document-service."""

import httpx
from fastapi import HTTPException, status

from app.core.config import settings


def _get_service_token() -> str:
    resp = httpx.post(
        f"{settings.identity_service_url}/api/v1/auth/service-token",
        json={"source_service": "retrieval-service", "target_service": "consent-service"},
        timeout=3.0,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def require_consent(tenant_id: str, patient_id: str, scope: list[str], purpose: str) -> None:
    """Fails closed: any error talking to identity-service or consent-service is a
    denial, never an implicit allow."""
    try:
        token = _get_service_token()
        resp = httpx.post(
            f"{settings.consent_service_url}/api/v1/consents/check",
            headers={"Authorization": f"Bearer {token}"},
            json={"tenant_id": tenant_id, "patient_id": patient_id, "scope": scope, "purpose": purpose},
            timeout=3.0,
        )
        resp.raise_for_status()
        result = resp.json()
    except httpx.HTTPError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Consent service unavailable — failing closed") from e

    if not result.get("allowed"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Consent check denied: {result.get('reason')}")
