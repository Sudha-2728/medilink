"""Resolves which LLMProvider to use for a given tenant — fetched from
tenant-service's per-tenant ai_provider config at pipeline-run time (section 7a:
"per-tenant override of the default LLMProvider"), never hardcoded to Gemini."""

import httpx

from app.core.config import settings
from app.providers.base import LLMProvider
from app.providers.gemini_provider import GeminiProvider
from app.providers.mock_provider import MockProvider
from app.providers.self_hosted_provider import SelfHostedProvider

_PROVIDERS: dict[str, type[LLMProvider]] = {
    "gemini": GeminiProvider,
    "self-hosted": SelfHostedProvider,
    "mock": MockProvider,
}


def get_tenant_ai_provider_name(tenant_id: str) -> str:
    try:
        resp = httpx.get(
            f"{settings.tenant_service_url}/api/v1/tenants/{tenant_id}/config/ai_provider",
            timeout=3.0,
        )
        if resp.status_code == 200:
            return resp.json()["config_value"].get("provider", "gemini")
    except httpx.HTTPError:
        pass
    return "gemini"


def get_provider_for_tenant(tenant_id: str) -> LLMProvider:
    provider_name = get_tenant_ai_provider_name(tenant_id)
    provider_cls = _PROVIDERS.get(provider_name, GeminiProvider)
    return provider_cls()
