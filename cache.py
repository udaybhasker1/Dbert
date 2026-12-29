"""Small async cache abstraction with Redis and in-memory implementations."""
from __future__ import annotations

import json
import time
from typing import Any, Protocol

try:
    from redis.asyncio import Redis
    from redis.exceptions import RedisError
except ImportError:  # Redis is only required when REDIS_URL is configured.
    Redis = Any  # type: ignore[misc,assignment]

    class RedisError(Exception):
        pass


class Cache(Protocol):
    async def get(self, key: str) -> Any | None: ...
    async def set(self, key: str, value: Any, ttl_seconds: int) -> None: ...
    async def close(self) -> None: ...


class InMemoryTTLCache:
    """Process-local cache intended for tests and single-process development."""

    def __init__(self) -> None:
        self._items: dict[str, tuple[float, str]] = {}

    async def get(self, key: str) -> Any | None:
        item = self._items.get(key)
        if item is None:
            return None
        expires_at, payload = item
        if expires_at <= time.monotonic():
            self._items.pop(key, None)
            return None
        return json.loads(payload)

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            return
        self._items[key] = (time.monotonic() + ttl_seconds, json.dumps(value))

    async def close(self) -> None:
        self._items.clear()


class RedisTTLCache:
    """Redis-backed JSON cache. Values expire automatically using Redis TTL."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    @classmethod
    def from_url(cls, url: str) -> "RedisTTLCache":
        if not hasattr(Redis, "from_url"):
            raise RuntimeError("Install the 'redis' package to enable Redis caching")
        return cls(Redis.from_url(url, decode_responses=True))

    async def get(self, key: str) -> Any | None:
        payload = await self.redis.get(key)
        return json.loads(payload) if payload is not None else None

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        if ttl_seconds > 0:
            await self.redis.set(key, json.dumps(value), ex=ttl_seconds)

    async def close(self) -> None:
        await self.redis.aclose()


class ResilientCache:
    """Use Redis when available; transparently fall back to local TTL cache.

    The fallback prevents a Redis outage from failing curriculum requests.
    It is per-process, so it is not a shared cache across multiple workers.
    """

    def __init__(self, primary: Cache, fallback: Cache | None = None) -> None:
        self.primary = primary
        self.fallback = fallback or InMemoryTTLCache()
        self._primary_healthy = True

    async def get(self, key: str) -> Any | None:
        if self._primary_healthy:
            try:
                return await self.primary.get(key)
            except (RedisError, OSError, ConnectionError):
                self._primary_healthy = False
        return await self.fallback.get(key)

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        if self._primary_healthy:
            try:
                await self.primary.set(key, value, ttl_seconds)
                return
            except (RedisError, OSError, ConnectionError):
                self._primary_healthy = False
        await self.fallback.set(key, value, ttl_seconds)

    async def close(self) -> None:
        for cache in (self.primary, self.fallback):
            try:
                await cache.close()
            except Exception:
                # Shutdown should not be blocked by an unavailable cache.
                pass
