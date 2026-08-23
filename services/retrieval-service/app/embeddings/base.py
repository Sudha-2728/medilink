"""EmbeddingProvider interface — mirrors LLMProvider in ai-orchestration-service.
Pipeline/API code never calls sentence-transformers (or any embedding model)
directly; it only ever talks to this interface, so swapping the embedding model
is a config/class change, not a rewrite of search or indexing logic."""

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    @property
    @abstractmethod
    def dimensions(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        raise NotImplementedError
