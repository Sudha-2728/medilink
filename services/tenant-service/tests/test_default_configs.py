from app.api.schemas import DEFAULT_CONFIGS


def test_default_configs_cover_required_keys():
    """New tenant should be usable immediately with sane, tunable-without-redeploy defaults."""
    for key in ("ai_provider", "consent_defaults", "feature_flags", "branding", "rate_limits"):
        assert key in DEFAULT_CONFIGS


def test_default_ai_provider_is_gemini():
    assert DEFAULT_CONFIGS["ai_provider"]["provider"] == "gemini"
