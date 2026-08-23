from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt

from app.core.config import settings


def get_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    return authorization.split(" ", 1)[1]


def _decode(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            settings.jwt_signing_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_aud": False},
        )
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")


def get_current_claims(token: str = Depends(get_bearer_token)) -> dict:
    claims = _decode(token)
    if claims.get("token_kind") != "user":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User token required")
    return claims


def get_service_claims(token: str = Depends(get_bearer_token)) -> dict:
    claims = _decode(token)
    if claims.get("token_kind") != "service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Service token required")
    if claims.get("aud") != "document-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    return claims


def get_any_claims(token: str = Depends(get_bearer_token)) -> dict:
    """Document reads are called both by hospital-staff users (browsing a chart)
    and by backend services (ai-orchestration-service fetching bytes to run
    extraction) — accept either, same pattern as consent-service's check endpoint.
    A service-token caller has no tenant_id claim, so it must pass tenant_id
    explicitly as a query param on the request; a user-token caller's tenant_id
    always comes from their own claims and cannot be overridden by the caller."""
    claims = _decode(token)
    kind = claims.get("token_kind")
    if kind == "service" and claims.get("aud") != "document-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    if kind not in ("service", "user"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid token kind")
    return claims


def require_role(*allowed_roles: str):
    def _check(claims: dict = Depends(get_current_claims)) -> dict:
        if claims.get("role") not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return claims

    return _check
