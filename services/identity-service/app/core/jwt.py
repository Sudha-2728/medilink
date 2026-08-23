"""JWT issuance for MediLink AI.

Two distinct token kinds are issued here, both signed by identity-service:

1. User-facing access tokens — used by web-app via api-gateway, carry sub/tenant_id/role.
2. Service-to-service tokens — used by one backend service to call another. Every
   service MUST validate `token_kind == "service"` + `aud` before trusting a
   service-to-service call. No service ever accepts a request without doing this.
"""

import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import settings


class TokenError(Exception):
    pass


def issue_user_access_token(user_id: str, tenant_id: str, role: str, user_type: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "role": role,
        "user_type": user_type,
        "token_kind": "user",
        "iat": now,
        "exp": now + timedelta(seconds=settings.jwt_access_token_ttl_seconds),
        "jti": str(uuid.uuid4()),
        "iss": "identity-service",
    }
    return jwt.encode(claims, settings.jwt_signing_key, algorithm=settings.jwt_algorithm)


def issue_service_token(source_service: str, target_service: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": source_service,
        "aud": target_service,
        "token_kind": "service",
        "iat": now,
        "exp": now + timedelta(seconds=settings.jwt_service_token_ttl_seconds),
        "jti": str(uuid.uuid4()),
        "iss": "identity-service",
    }
    return jwt.encode(claims, settings.jwt_signing_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    try:
        # aud is validated explicitly by callers (see security.get_service_claims),
        # not here, since a user token has no aud at all.
        return jwt.decode(
            token,
            settings.jwt_signing_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_aud": False},
        )
    except JWTError as e:
        raise TokenError(str(e)) from e
