"""A third, explicitly-a-test-double provider — NOT one of the two the master
prompt asks for, but necessary to demonstrate the pipeline runs correctly without
a real Gemini API key in this environment. Selected the same way any provider is:
via a tenant's ai_provider config override (provider: "mock"). Returns
deterministic, clearly-fake data so it can never be confused with a real
extraction in logs or downstream data."""

from app.providers.base import ExtractionResult, LLMProvider


class MockProvider(LLMProvider):
    def extract(self, *, document_text: str, json_schema: dict, prompt_template: str) -> ExtractionResult:
        facts = [
            {
                "code": "MOCK-0001",
                "display": "Mock extracted finding (test provider, not real data)",
                "fact_type": "condition",
            }
        ]
        return ExtractionResult(facts=facts, confidence_score=0.5, model_name="mock-provider-v1")

    def classify_document(self, *, document_text: str, known_types: list[str]) -> str:
        return known_types[0] if known_types else "unknown"
