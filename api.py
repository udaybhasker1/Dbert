"""Runnable demonstration API. Replace load_curriculum with the LMS data adapter."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from app.cache import InMemoryTTLCache, RedisTTLCache, ResilientCache
from app.service import CurriculumService


async def load_curriculum(course_id: str) -> dict[str, Any]:
    """Demo loader. Replace with the authenticated DB/LMS query in production."""
    # A real adapter should fetch the course's current curriculum from its source.
    return {
        "course_id": course_id,
        "title": f"Curriculum for {course_id}",
        "modules": [],
        "source": "demo-adapter",
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_url = os.getenv("REDIS_URL", "").strip()
    ttl = int(os.getenv("CACHE_TTL_SECONDS", "300"))
    if redis_url:
        cache = ResilientCache(RedisTTLCache.from_url(redis_url), InMemoryTTLCache())
    else:
        cache = InMemoryTTLCache()
    app.state.curriculum_service = CurriculumService(cache, load_curriculum, ttl)
    yield
    await cache.close()


app = FastAPI(
    title="DBERT Curriculum Cache Demo",
    description="Demonstrates reducing repeated curriculum source lookups with TTL caching.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/curriculum/{course_id}")
async def get_curriculum(course_id: str, request: Request):
    if not course_id.strip() or len(course_id) > 128:
        raise HTTPException(status_code=400, detail="Invalid course_id")
    service: CurriculumService = request.app.state.curriculum_service
    try:
        result, cache_hit = await service.get_curriculum(course_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Curriculum source unavailable") from exc
    return {**result, "cache": {"hit": cache_hit}}
