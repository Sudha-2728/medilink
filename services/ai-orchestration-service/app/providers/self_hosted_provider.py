"""Stub for a future self-hosted model provider (e.g. a fine-tuned open-weight
model run in-cluster), per the master prompt's build order — implement Gemini
first, stub this for later. Selecting it via tenant config today raises a clear
NotImplementedError rather than pretending to work."""

from app.providers.base import ExtractionResult, LLMProvider


class SelfHostedProvider(LLMProvider):
    def extract(self, *, document_text: str, json_schema: dict, prompt_template: str) -> ExtractionResult:
        raise NotImplementedError("SelfHostedProvider is not implemented yet")

    def classify_document(self, *, document_text: str, known_types: list[str]) -> str:
        raise NotImplementedError("SelfHostedProvider is not implemented yet")
