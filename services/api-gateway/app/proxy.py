"""The actual reverse-proxy logic: resolve a path prefix to a backend service,
rate-limit, forward the request verbatim (method, headers, query, body), and
stream the response back unchanged. The gateway does not reinterpret or
re-authorize the request beyond rate limiting — every backend service still
independently validates the JWT and enforces its own RBAC/consent checks."""

import httpx
from fastapi import HTTPException, Request, Response, status

from app.core.config import settings
from app.core.jwt_utils import best_effort_claims
from app.core.rate_limit_config import get_rate_limit_for_tenant
from app.core.rate_limiter import RateLimitExceeded, check_and_increment
from app.core.service_map import SERVICE_MAP

# Headers that must never be blindly forwarded across a proxy hop.
_HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}


async def _resolve_rate_limit_key_and_limit(request: Request) -> tuple[str, int]:
    claims = best_effort_claims(request.headers.get("authorization"))
    tenant_id = claims.get("tenant_id") if claims else None

    if tenant_id:
        limit = await get_rate_limit_for_tenant(tenant_id)
        return f"tenant:{tenant_id}", limit

    client_ip = request.client.host if request.client else "unknown"
    return f"ip:{client_ip}", settings.default_rate_limit_per_minute


async def proxy_request(service_name: str, path: str, request: Request, http_client: httpx.AsyncClient) -> Response:
    base_url = SERVICE_MAP.get(service_name)
    if base_url is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown service: {service_name}")

    rate_limit_key, limit = await _resolve_rate_limit_key_and_limit(request)
    try:
        await check_and_increment(rate_limit_key, limit)
    except RateLimitExceeded as e:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Rate limit exceeded: {e.current}/{e.limit} requests this minute",
        )

    target_url = f"{base_url}/api/v1/{path}"
    forward_headers = {k: v for k, v in request.headers.items() if k.lower() not in _HOP_BY_HOP_HEADERS}
    body = await request.body()

    try:
        upstream_response = await http_client.request(
            request.method,
            target_url,
            params=request.query_params,
            headers=forward_headers,
            content=body,
            timeout=settings.proxy_timeout_seconds,
        )
    except httpx.HTTPError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Upstream service '{service_name}' unreachable: {e}")

    response_headers = {
        k: v for k, v in upstream_response.headers.items() if k.lower() not in _HOP_BY_HOP_HEADERS
    }
    return Response(
        content=upstream_response.content,
        status_code=upstream_response.status_code,
        headers=response_headers,
    )
