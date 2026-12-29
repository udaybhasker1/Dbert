"""Curriculum lookup service; cache key includes every lookup dimension."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Awaitable, Callable
from typing import Any

from app.cache import Cache

CurriculumLoader = Callable[[str], Awaitable[dict[str, Any]]]


def curriculum_cache_key(course_id: str) -> str:
    normalized = course_id.strip().lower()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return f"dbert:curriculum:v1:{digest}"


class CurriculumService:
    def __init__(
        self,
        cache: Cache,
        loader: CurriculumLoader,
        ttl_seconds: int = 300,
    ) -> None:
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be >= 0")
        self.cache = cache
        self.loader = loader
        self.ttl_seconds = ttl_seconds

    async def get_curriculum(self, course_id: str) -> tuple[dict[str, Any], bool]:
        key = curriculum_cache_key(course_id)
        cached = await self.cache.get(key)
        if cached is not None:
            return cached, True

        # Only successful loader results are cached. Exceptions propagate.
        result = await self.loader(course_id)
        await self.cache.set(key, result, self.ttl_seconds)
        return result, False
