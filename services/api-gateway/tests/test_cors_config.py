from app.core.config import Settings


def test_default_cors_origin_is_webapp_dev_server():
    settings = Settings()
    assert "http://localhost:3000" in settings.cors_allowed_origins


def test_comma_separated_origins_are_split_and_trimmed():
    settings = Settings(cors_allowed_origins_raw="http://a.com, http://b.com")
    assert settings.cors_allowed_origins == ["http://a.com", "http://b.com"]
