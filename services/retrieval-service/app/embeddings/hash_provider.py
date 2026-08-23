"""Deterministic, dependency-free embedding provider — the current default for
this service. A real model-backed provider (e.g. Hugging Face
sentence-transformers, per the platform's tech stack) can be dropped in behind
the same EmbeddingProvider interface without touching indexing or search logic;
it was pulled from this build because its model/runtime download (~200MB+ of
torch and transformer weights) could not complete reliably over this
environment's network. Vectors here are NOT semantically meaningful — same text
always yields the same vector, but similarity between different texts carries no
real linguistic meaning. This is sufficient to prove out and exercise this
service's actual plumbing (indexing, pgvector storage, cosine search, the
consent gate, tenant RLS) end-to-end; it is not sufficient for production-quality
semantic search, which needs a real embedding model swapped in via this same
interface."""

import hashlib

from app.core.config import settings
from app.embeddings.base import EmbeddingProvider


class HashEmbeddingProvider(EmbeddingProvider):
    @property
    def dimensions(self) -> int:
        return settings.embedding_dimensions

    def embed(self, text: str) -> list[float]:
        dims = self.dimensions
        vector = [0.0] * dims
        for i in range(dims):
            digest = hashlib.sha256(f"{text}:{i}".encode("utf-8")).digest()
            # Map each byte-derived int to [-1, 1] deterministically.
            vector[i] = (int.from_bytes(digest[:4], "big") / 2**32) * 2 - 1
        norm = sum(v * v for v in vector) ** 0.5
        return [v / norm for v in vector] if norm else vector
