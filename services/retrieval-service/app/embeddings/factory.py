"""Single seam for embedding-provider selection — search/index code calls
get_embedding_provider() and never instantiates a provider class directly, so
swapping in a real model-backed implementation later (see hash_provider.py's
docstring for why there isn't one in this build) is a one-line change here."""

from app.embeddings.base import EmbeddingProvider
from app.embeddings.hash_provider import HashEmbeddingProvider

_instance: EmbeddingProvider | None = None


def get_embedding_provider() -> EmbeddingProvider:
    global _instance
    if _instance is None:
        _instance = HashEmbeddingProvider()
    return _instance
