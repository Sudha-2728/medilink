import pytest
from unittest.mock import patch


class FakeAsyncRedis:
    """Minimal in-memory stand-in for redis.asyncio.Redis, just enough surface
    for rate_limiter.py and rate_limit_config.py — unit tests never hit a real
    Redis, per the platform's rule to mock dependent services."""

    def __init__(self):
        self.store: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        current = int(self.store.get(key, "0")) + 1
        self.store[key] = str(current)
        return current

    async def expire(self, key: str, seconds: int) -> None:
        self.ttls[key] = seconds

    async def get(self, key: str):
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = value
        if ex is not None:
            self.ttls[key] = ex


@pytest.fixture
def fake_redis():
    return FakeAsyncRedis()


@pytest.fixture(autouse=True)
def patch_redis(fake_redis):
    # Patch where get_redis is looked up (each module did `from ... import
    # get_redis`, binding its own local name), not where it's defined.
    with patch("app.core.rate_limiter.get_redis", return_value=fake_redis), patch(
        "app.core.rate_limit_config.get_redis", return_value=fake_redis
    ):
        yield fake_redis
