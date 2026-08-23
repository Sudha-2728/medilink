"""Same auth pattern as every other service: no request is trusted without a JWT
issued by identity-service."""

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
    if claims.get("aud") != "clinical-record-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    return claims


def get_staff_or_pipeline_claims(token: str = Depends(get_bearer_token)) -> dict:
    """Writing clinical facts is allowed from two callers: a logged-in hospital
    staff member entering data directly, or ai-orchestration-service writing
    AI-extracted facts from the async pipeline. Deliberately narrower than
    get_service_claims alone — restricted to that one specific service by `sub`,
    so no other backend service can write clinical facts just because it holds
    some valid service token scoped to this service."""
    claims = _decode(token)
    if claims.get("token_kind") == "user":
        if claims.get("role") not in ("hospital_staff", "hospital_admin", "platform_admin"):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return claims
    if claims.get("token_kind") == "service":
        if claims.get("aud") != "clinical-record-service":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
        if claims.get("sub") != "ai-orchestration-service":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "This service may not write clinical facts")
        return claims
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid token kind")


def require_role(*allowed_roles: str):
    def _check(claims: dict = Depends(get_current_claims)) -> dict:
        if claims.get("role") not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return claims

    return _check
