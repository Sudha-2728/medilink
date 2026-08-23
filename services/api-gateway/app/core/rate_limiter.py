"""Fixed-window rate limiting keyed on tenant (when a valid JWT is present) or
client IP (unauthenticated requests, e.g. login) — Redis INCR + a 60s expiry on
first increment in the window. Simple and adequate for a fixed-window limiter;
callers get RateLimitExceeded and turn that into a 429."""

import time

from app.core.redis_client import get_redis

_KEY_PREFIX = "gateway:rate_limit:"


class RateLimitExceeded(Exception):
    def __init__(self, limit: int, current: int):
        self.limit = limit
        self.current = current
        super().__init__(f"Rate limit exceeded: {current}/{limit} requests this minute")


async def check_and_increment(key: str, limit: int) -> None:
    redis_client = get_redis()
    window = int(time.time() // 60)
    redis_key = f"{_KEY_PREFIX}{key}:{window}"

    current = await redis_client.incr(redis_key)
    if current == 1:
        await redis_client.expire(redis_key, 60)

    if current > limit:
        raise RateLimitExceeded(limit, current)
