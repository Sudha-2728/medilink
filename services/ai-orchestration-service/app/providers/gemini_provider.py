"""GeminiProvider — the first real LLMProvider implementation, per the master
prompt's build order (implement GeminiProvider first, stub SelfHostedProvider for
later). Uses the Google Gen AI SDK. Requires GOOGLE_API_KEY; raises a clear
configuration error rather than silently no-op'ing if it's missing — a missing key
must never be mistaken for "extraction ran and found nothing"."""

import json

from google import genai

from app.core.config import settings
from app.providers.base import ExtractionResult, LLMProvider


class GeminiProviderConfigError(Exception):
    pass


class GeminiProvider(LLMProvider):
    def __init__(self):
        if not settings.google_api_key:
            raise GeminiProviderConfigError(
                "GOOGLE_API_KEY is not configured — GeminiProvider cannot run. "
                "Set it, or configure this tenant to use a different ai_provider."
            )
        self._client = genai.Client(api_key=settings.google_api_key)
        self._model = settings.gemini_model

    def extract(self, *, document_text: str, json_schema: dict, prompt_template: str) -> ExtractionResult:
        prompt = prompt_template.format(document_text=document_text, json_schema=json.dumps(json_schema))
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        parsed = json.loads(response.text)
        facts = parsed.get("facts", [])
        confidence = float(parsed.get("confidence_score", 0.0))
        return ExtractionResult(facts=facts, confidence_score=confidence, model_name=self._model)

    def classify_document(self, *, document_text: str, known_types: list[str]) -> str:
        prompt = (
            f"Classify this clinical document into exactly one of: {', '.join(known_types)}.\n"
            f"Respond with only the type name.\n\nDocument:\n{document_text[:2000]}"
        )
        response = self._client.models.generate_content(model=self._model, contents=prompt)
        guess = response.text.strip()
        return guess if guess in known_types else known_types[0]
