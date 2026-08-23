"""Fetches per-tenant consent defaults from tenant-service rather than hardcoding
them here (section 7 of the master prompt: consent policy defaults are tenant
config, not a global constant). Falls back to a local default only if
tenant-service is unreachable or the tenant has no override yet — this service
must still degrade gracefully, it just should not silently misbehave."""

import httpx

from app.core.config import settings

_FALLBACK_DEFAULTS = {"default_expiry_days": settings.default_expiry_days, "required_purposes": ["treatment"]}


def get_consent_defaults(tenant_id: str) -> dict:
    try:
        resp = httpx.get(
            f"{settings.tenant_service_url}/api/v1/tenants/{tenant_id}/config/consent_defaults",
            timeout=3.0,
        )
        if resp.status_code == 200:
            return resp.json()["config_value"]
    except httpx.HTTPError:
        pass
    return dict(_FALLBACK_DEFAULTS)
