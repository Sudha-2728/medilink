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


def get_any_claims(token: str = Depends(get_bearer_token)) -> dict:
    """Semantic search is called both by hospital staff (user token) and by other
    backend services (e.g. ai-orchestration-service building context for an
    analysis step) — accept either, same pattern as consent-service and
    document-service. A service caller must pass tenant_id explicitly."""
    claims = _decode(token)
    kind = claims.get("token_kind")
    if kind == "service" and claims.get("aud") != "retrieval-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    if kind not in ("service", "user"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid token kind")
    return claims


def get_indexer_claims(token: str = Depends(get_bearer_token)) -> dict:
    """Indexing (writing embeddings) is restricted to ai-orchestration-service
    specifically — narrower than "any service holding a retrieval-service-scoped
    token", same reasoning as clinical-record-service's fact-write gate."""
    claims = _decode(token)
    if claims.get("token_kind") != "service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Service token required")
    if claims.get("aud") != "retrieval-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Token not scoped to this service")
    if claims.get("sub") != "ai-orchestration-service":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This service may not write to the index")
    return claims
