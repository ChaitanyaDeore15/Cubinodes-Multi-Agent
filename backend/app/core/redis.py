import logging
import time
from typing import Optional, Any
import redis.asyncio as aioredis
from app.core.config import settings

logger = logging.getLogger(__name__)

# Fallback in-memory store for dev/testing when Redis service is offline
_in_memory_cache: dict[str, Any] = {}
_redis_client: Optional[aioredis.Redis] = None


def get_redis_client() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.get_redis_url(),
            encoding="utf-8",
            decode_responses=True,
            socket_timeout=2.0,
            socket_connect_timeout=2.0,
        )
    return _redis_client


class RedisService:
    @staticmethod
    async def get(key: str) -> Optional[str]:
        try:
            client = get_redis_client()
            return await client.get(key)
        except Exception:
            return _in_memory_cache.get(key)

    @staticmethod
    async def set(key: str, value: str, expire: Optional[int] = None) -> bool:
        try:
            client = get_redis_client()
            await client.set(key, value, ex=expire)
            return True
        except Exception:
            _in_memory_cache[key] = value
            return True

    @staticmethod
    async def delete(key: str) -> bool:
        try:
            client = get_redis_client()
            await client.delete(key)
            return True
        except Exception:
            _in_memory_cache.pop(key, None)
            return True


async def check_redis_connection() -> dict:
    """Probes live Redis connectivity and measures round-trip latency."""
    start = time.time()
    try:
        client = get_redis_client()
        pong = await client.ping()
        latency = round((time.time() - start) * 1000, 2)
        return {"connected": True, "ping": pong, "latency_ms": latency}
    except Exception as e:
        # If external Redis container isn't running yet, report graceful fallback
        return {
            "connected": False,
            "error": str(e),
            "fallback_active": True,
            "latency_ms": 0.0,
        }
