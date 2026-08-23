"""Resolves the requests-per-minute limit to enforce for a tenant. The limit
itself is tied to billing-service's plan tiers and cached into tenant-service's
config (section 7a) — the gateway reads it from tenant-service, exactly like
every other service reads tenant config, and caches the result in Redis with a
short TTL (section 7d: "fetch on startup/first-use and cache with TTL +
invalidation... never read another service's DB directly"). A cache miss or an
unreachable tenant-service falls back to the platform default rather than
failing the request — a wrong-but-safe rate limit beats an outage cascading
into every request being rejected."""

import json

import httpx

from app.core.config import settings
from app.core.redis_client import get_redis

_CACHE_KEY_PREFIX = "gateway:rate_limit_config:"


async def get_rate_limit_for_tenant(tenant_id: str) -> int:
    redis_client = get_redis()
    cache_key = f"{_CACHE_KEY_PREFIX}{tenant_id}"

    cached = await redis_client.get(cache_key)
    if cached is not None:
        return json.loads(cached)

    limit = settings.default_rate_limit_per_minute
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.tenant_service_url}/api/v1/tenants/{tenant_id}/config/rate_limits")
        if resp.status_code == 200:
            limit = resp.json()["config_value"].get("requests_per_minute", limit)
    except httpx.HTTPError:
        pass

    await redis_client.set(cache_key, json.dumps(limit), ex=settings.rate_limit_config_cache_ttl_seconds)
    return limit
