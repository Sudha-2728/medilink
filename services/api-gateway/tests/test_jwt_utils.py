from app.core.jwt_utils import best_effort_claims


def test_missing_header_returns_none():
    assert best_effort_claims(None) is None


def test_non_bearer_header_returns_none():
    assert best_effort_claims("Basic abc123") is None


def test_garbage_token_returns_none_not_an_exception():
    assert best_effort_claims("Bearer not-a-real-jwt") is None


def test_valid_token_returns_claims():
    from jose import jwt

    from app.core.config import settings

    token = jwt.encode({"tenant_id": "t-1", "token_kind": "user"}, settings.jwt_signing_key, algorithm=settings.jwt_algorithm)
    claims = best_effort_claims(f"Bearer {token}")
    assert claims["tenant_id"] == "t-1"
