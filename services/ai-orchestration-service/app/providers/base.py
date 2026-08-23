"""The LLMProvider interface. Pipeline code (app/pipeline/*) NEVER calls Gemini or
any other LLM SDK directly — it only ever talks to this interface, per the master
prompt's explicit rule. Swapping providers (globally, or per-tenant via
tenant-service's ai_provider config) means picking a different class here, never
touching pipeline logic."""

from abc import ABC, abstractmethod


class ExtractionResult:
    def __init__(self, facts: list[dict], confidence_score: float, model_name: str):
        self.facts = facts
        self.confidence_score = confidence_score
        self.model_name = model_name


class LLMProvider(ABC):
    @abstractmethod
    def extract(self, *, document_text: str, json_schema: dict, prompt_template: str) -> ExtractionResult:
        """Extracts structured facts from document_text according to json_schema,
        using the given prompt template. Returns an ExtractionResult carrying the
        facts, an overall confidence score, and the concrete model name used —
        the caller writes that model name into extracted_by_model provenance."""
        raise NotImplementedError

    @abstractmethod
    def classify_document(self, *, document_text: str, known_types: list[str]) -> str:
        """Returns the best-matching document_type from known_types."""
        raise NotImplementedError
