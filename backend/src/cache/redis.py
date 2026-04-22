"""Redis cache client and helpers."""

import json
from typing import Any, Optional

import redis.asyncio as redis

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("cache.redis")

# Global redis client (initialized on app startup)
redis_client: Optional[redis.Redis] = None


async def init_redis() -> None:
    """Initialize the Redis connection."""
    global redis_client
    try:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
        await redis_client.ping()
        logger.info("redis_connected", url=settings.REDIS_URL)
    except Exception as e:
        logger.warning("redis_connection_failed", error=str(e))
        redis_client = None


async def close_redis() -> None:
    """Close the Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()
        logger.info("redis_disconnected")


async def get_cache(key: str) -> Optional[Any]:
    """Get a value from Redis cache. Returns None on miss or if Redis is unavailable."""
    if not redis_client:
        return None
    try:
        value = await redis_client.get(key)
        if value:
            logger.debug("cache_hit", key=key)
            return json.loads(value)
        logger.debug("cache_miss", key=key)
        return None
    except Exception as e:
        logger.warning("cache_get_error", key=key, error=str(e))
        return None


async def set_cache(key: str, value: Any, ttl: int = 300) -> None:
    """Set a value in Redis cache with TTL (default 300 seconds)."""
    if not redis_client:
        return
    try:
        await redis_client.setex(key, ttl, json.dumps(value, default=str))
        logger.debug("cache_set", key=key, ttl=ttl)
    except Exception as e:
        logger.warning("cache_set_error", key=key, error=str(e))


async def delete_cache(pattern: str) -> None:
    """Delete cache keys matching a pattern."""
    if not redis_client:
        return
    try:
        keys = []
        async for key in redis_client.scan_iter(match=pattern):
            keys.append(key)
        if keys:
            await redis_client.delete(*keys)
            logger.debug("cache_invalidated", pattern=pattern, count=len(keys))
    except Exception as e:
        logger.warning("cache_delete_error", pattern=pattern, error=str(e))
