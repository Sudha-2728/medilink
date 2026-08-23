"""Pushes plan/rate-limit changes into tenant-service's config table so every
other service keeps reading rate limits from the one place it already checks
(tenant-service), rather than each service having to call billing-service
directly on every request. billing-service stays the source of truth for what
the plan tiers mean; tenant-service just caches the current tenant->tier
mapping. Best-effort: a failure here is logged by the caller and does not roll
back the Stripe-driven plan change itself, since the tenant-service cache will
naturally self-correct on the next webhook/replay."""

import httpx

from app.core.config import settings


def push_rate_limits(tenant_id: str, plan_tier: str, limits: dict) -> None:
    httpx.put(
        f"{settings.tenant_service_url}/api/v1/tenants/{tenant_id}/config",
        json={"config_key": "rate_limits", "config_value": {"plan_tier": plan_tier, **limits}},
        timeout=5.0,
    ).raise_for_status()
