import pytest

from app.providers.mock_provider import MockProvider
from app.providers.self_hosted_provider import SelfHostedProvider


def test_mock_provider_extract_returns_fake_but_valid_shape():
    provider = MockProvider()
    result = provider.extract(document_text="anything", json_schema={}, prompt_template="")
    assert result.facts
    assert 0.0 <= result.confidence_score <= 1.0
    assert result.model_name == "mock-provider-v1"


def test_mock_provider_classify_defaults_to_first_known_type():
    provider = MockProvider()
    assert provider.classify_document(document_text="x", known_types=["clinical_note", "lab_report"]) == "clinical_note"


def test_self_hosted_provider_is_a_documented_stub():
    provider = SelfHostedProvider()
    with pytest.raises(NotImplementedError):
        provider.extract(document_text="x", json_schema={}, prompt_template="")
    with pytest.raises(NotImplementedError):
        provider.classify_document(document_text="x", known_types=[])


def test_gemini_provider_requires_api_key(monkeypatch):
    from app.core.config import settings
    from app.providers.gemini_provider import GeminiProvider, GeminiProviderConfigError

    monkeypatch.setattr(settings, "google_api_key", None)
    with pytest.raises(GeminiProviderConfigError):
        GeminiProvider()
