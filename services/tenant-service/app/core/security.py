from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt

from app.core.config import settings


def get_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    return authorization.split(" ", 1)[1]


def _decode(token: str) -> dict:
    try:
        # aud is validated explicitly below (get_service_claims), not by jose itself,
        # since user tokens carry no aud claim at all.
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
    if claims.get("aud") != "tenant-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    return claims


def get_staff_or_billing_claims(token: str = Depends(get_bearer_token)) -> dict:
    """Config writes are allowed from a hospital admin directly, or from
    billing-service specifically pushing a plan-driven rate-limit change after a
    Stripe webhook — narrower than "any service holding a tenant-service-scoped
    token", same reasoning as clinical-record-service's fact-write gate."""
    claims = _decode(token)
    if claims.get("token_kind") == "user":
        if claims.get("role") not in ("hospital_admin", "platform_admin"):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return claims
    if claims.get("token_kind") == "service":
        if claims.get("aud") != "tenant-service":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
        if claims.get("sub") != "billing-service":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "This service may not write tenant config")
        return claims
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid token kind")


def require_role(*allowed_roles: str):
    def _check(claims: dict = Depends(get_current_claims)) -> dict:
        if claims.get("role") not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return claims

    return _check
