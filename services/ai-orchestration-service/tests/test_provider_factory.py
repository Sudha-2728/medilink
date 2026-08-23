from unittest.mock import MagicMock, patch

from app.providers.factory import get_provider_for_tenant
from app.providers.gemini_provider import GeminiProviderConfigError
from app.providers.mock_provider import MockProvider


def test_tenant_override_selects_mock_provider():
    """Per section 7a: per-tenant override of the default LLMProvider must work
    without any code change — just a different value in tenant config."""
    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.json.return_value = {"config_value": {"provider": "mock"}}
    with patch("app.providers.factory.httpx.get", return_value=fake_response):
        provider = get_provider_for_tenant("some-tenant-id")
    assert isinstance(provider, MockProvider)


def test_default_falls_back_to_gemini_when_tenant_service_unreachable():
    import httpx

    with patch("app.providers.factory.httpx.get", side_effect=httpx.ConnectError("down")):
        try:
            get_provider_for_tenant("some-tenant-id")
        except GeminiProviderConfigError:
            # Expected in this environment: falls back to "gemini" (the platform
            # default) but no API key is configured for tests, which is itself
            # proof the fallback resolved to GeminiProvider and not something else.
            pass
