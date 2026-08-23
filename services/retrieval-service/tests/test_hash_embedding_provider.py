from app.embeddings.hash_provider import HashEmbeddingProvider


def test_deterministic_same_text_same_vector():
    provider = HashEmbeddingProvider()
    assert provider.embed("hypertension") == provider.embed("hypertension")


def test_different_text_different_vector():
    provider = HashEmbeddingProvider()
    assert provider.embed("hypertension") != provider.embed("diabetes")


def test_vector_has_configured_dimensions():
    provider = HashEmbeddingProvider()
    assert len(provider.embed("anything")) == provider.dimensions


def test_vector_is_unit_normalized():
    provider = HashEmbeddingProvider()
    vector = provider.embed("some clinical text")
    norm = sum(v * v for v in vector) ** 0.5
    assert abs(norm - 1.0) < 1e-6
