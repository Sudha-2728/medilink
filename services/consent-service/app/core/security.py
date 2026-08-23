"""Same pattern as identity-service/tenant-service: no request is trusted without a
JWT issued by identity-service, and every tenant-scoped query runs with the RLS GUC set."""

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
    if claims.get("aud") != "consent-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    return claims


def get_any_claims(token: str = Depends(get_bearer_token)) -> dict:
    """The consent-check endpoint is called by every other service (a service token
    scoped to consent-service) as well as directly by hospital-staff users (a user
    token) — so it accepts either, unlike the stricter single-kind dependencies above."""
    claims = _decode(token)
    kind = claims.get("token_kind")
    if kind == "service" and claims.get("aud") != "consent-service":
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
