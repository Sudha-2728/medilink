from app.embeddings.factory import get_embedding_provider
from app.embeddings.hash_provider import HashEmbeddingProvider


def test_factory_returns_hash_provider():
    provider = get_embedding_provider()
    assert isinstance(provider, HashEmbeddingProvider)


def test_factory_returns_a_singleton():
    assert get_embedding_provider() is get_embedding_provider()
