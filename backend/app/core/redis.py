"""Async Redis client helper and readiness probe."""

import asyncio

from app.core.config import settings
from redis.asyncio import Redis
from redis.exceptions import RedisError

_redis_client: Redis | None = None


def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


async def check_redis(timeout_s: float | None = None) -> bool:
    timeout = settings.readiness_timeout_s if timeout_s is None else timeout_s
    try:
        async with asyncio.timeout(timeout):
            return bool(await get_redis().ping())
    except (RedisError, OSError, TimeoutError):
        return False


async def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
    _redis_client = None
