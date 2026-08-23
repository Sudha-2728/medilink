"""The hard gate: this is called before every single read of patient clinical data
in this service, no exceptions. Not a TODO, not "we'll add it before launch" — every
route in api/routes.py that returns conditions/medications/observations/encounters
calls require_consent() first and lets it raise 403 on denial before touching the DB.
"""

import httpx
from fastapi import HTTPException, status

from app.core.config import settings


class ConsentGateError(Exception):
    pass


def _get_service_token() -> str:
    resp = httpx.post(
        f"{settings.identity_service_url}/api/v1/auth/service-token",
        json={"source_service": "clinical-record-service", "target_service": "consent-service"},
        timeout=3.0,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def require_consent(tenant_id: str, patient_id: str, scope: list[str], purpose: str) -> None:
    """Raises HTTPException(403) if consent does not cover the requested scope.
    Fails closed: any error talking to identity-service or consent-service is
    treated as a denial, never as an implicit allow."""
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
