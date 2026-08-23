from app.core.jwt import issue_service_token, issue_user_access_token, decode_token


def test_user_token_roundtrip():
    token = issue_user_access_token("user-1", "tenant-1", "hospital_admin", "hospital_staff")
    claims = decode_token(token)
    assert claims["sub"] == "user-1"
    assert claims["tenant_id"] == "tenant-1"
    assert claims["token_kind"] == "user"


def test_service_token_roundtrip():
    token = issue_service_token("document-service", "clinical-record-service")
    claims = decode_token(token)
    assert claims["token_kind"] == "service"
    assert claims["aud"] == "clinical-record-service"
