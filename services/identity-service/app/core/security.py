"""Shared FastAPI dependencies for validating inbound tokens and setting RLS tenant context.

This module is the pattern every other service copies: no service trusts a
request without validating a JWT issued by identity-service, and every
tenant-scoped query runs inside a session that has app.current_tenant_id set.
"""

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.db import get_db, set_request_tenant
from app.core.jwt import TokenError, decode_token


def get_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    return authorization.split(" ", 1)[1]


def get_current_claims(token: str = Depends(get_bearer_token)) -> dict:
    try:
        claims = decode_token(token)
    except TokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    if claims.get("token_kind") != "user":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User token required")
    return claims


def get_service_claims(token: str = Depends(get_bearer_token)) -> dict:
    try:
        claims = decode_token(token)
    except TokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired service token")
    if claims.get("token_kind") != "service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Service token required")
    if claims.get("aud") != "identity-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    return claims


def tenant_scoped_db(claims: dict = Depends(get_current_claims), db: Session = Depends(get_db)) -> Session:
    set_request_tenant(db, claims.get("tenant_id"))
    return db


def require_role(*allowed_roles: str):
    def _check(claims: dict = Depends(get_current_claims)) -> dict:
        if claims.get("role") not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return claims

    return _check
