import time
from collections import defaultdict, deque
from typing import Deque, Dict
from app.core.redis import get_redis_client
from app.core.exceptions import RateLimitExceededException


_local_buckets: Dict[str, Deque[float]] = defaultdict(deque)


class RateLimiter:
    """Sliding-window rate limiter using Redis with in-memory fallback."""

    @staticmethod
    async def check(key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = time.time()
        try:
            client = get_redis_client()
            redis_key = f"rl:{key}"
            pipe = client.pipeline()
            pipe.zremrangebyscore(redis_key, 0, now - window_seconds)
            pipe.zadd(redis_key, {f"{now}": now})
            pipe.zcard(redis_key)
            pipe.expire(redis_key, window_seconds)
            results = await pipe.execute()
            count = int(results[2])
            if count > limit:
                return False, 0
            return True, max(0, limit - count)
        except Exception:
            bucket = _local_buckets[key]
            cutoff = now - window_seconds
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False, 0
            bucket.append(now)
            return True, max(0, limit - len(bucket))

    @staticmethod
    async def enforce(key: str, limit: int, window_seconds: int = 60) -> None:
        allowed, _ = await RateLimiter.check(key, limit, window_seconds)
        if not allowed:
            raise RateLimitExceededException(limit)
