import json
from typing import Any, Callable, Optional
import redis.asyncio as aioredis
from service.config import get_settings

_redis: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(get_settings().redis_url, decode_responses=True)
    return _redis


async def cached(key: str, ttl_seconds: int, fetch_fn: Callable) -> Any:
    """Cache-aside helper. Returns cached value or calls fetch_fn and caches result."""
    r = await get_redis()
    raw = await r.get(key)
    if raw:
        return json.loads(raw)
    result = await fetch_fn()
    await r.set(key, json.dumps(result, default=str), ex=ttl_seconds)
    return result


async def invalidate(pattern: str):
    """Delete all keys matching a pattern."""
    r = await get_redis()
    keys = []
    async for key in r.scan_iter(match=pattern):
        keys.append(key)
    if keys:
        await r.delete(*keys)


async def get_cache_age_seconds(key: str, original_ttl_seconds: int) -> Optional[int]:
    """
    Return approximate age (in seconds) of a cached entry by subtracting its
    remaining TTL from the TTL it was set with. Returns None when the key
    doesn't exist or has no TTL set.

    Used by Batch 8 to surface per-platform data freshness in the prompt so the
    LLM can caveat answers when data is stale.
    """
    r = await get_redis()
    remaining = await r.ttl(key)
    if remaining < 0:
        return None
    return max(0, original_ttl_seconds - remaining)
