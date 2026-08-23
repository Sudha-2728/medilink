"""Best-effort JWT inspection at the gateway. The gateway is NOT the
authorization authority — every backend service still independently validates
the token and enforces its own role/consent checks, exactly as before. This
decode exists only to extract a tenant_id for rate-limit keying when a token is
present; an invalid or missing token is not an error here (the request is still
forwarded — the backend service is what actually rejects it), it just falls
back to IP-based rate limiting."""

from jose import JWTError, jwt

from app.core.config import settings


def best_effort_claims(authorization_header: str | None) -> dict | None:
    if not authorization_header or not authorization_header.lower().startswith("bearer "):
        return None
    token = authorization_header.split(" ", 1)[1]
    try:
        return jwt.decode(
            token,
            settings.jwt_signing_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_aud": False},
        )
    except JWTError:
        return None
