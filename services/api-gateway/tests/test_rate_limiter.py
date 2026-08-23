import pytest

from app.core.rate_limiter import RateLimitExceeded, check_and_increment


@pytest.mark.asyncio
async def test_allows_requests_under_the_limit():
    for _ in range(5):
        await check_and_increment("tenant-a", limit=10)


@pytest.mark.asyncio
async def test_blocks_requests_over_the_limit():
    for _ in range(5):
        await check_and_increment("tenant-b", limit=5)
    with pytest.raises(RateLimitExceeded):
        await check_and_increment("tenant-b", limit=5)


@pytest.mark.asyncio
async def test_different_keys_have_independent_counters():
    for _ in range(5):
        await check_and_increment("tenant-c", limit=5)
    # tenant-d should be unaffected by tenant-c's usage
    await check_and_increment("tenant-d", limit=5)
