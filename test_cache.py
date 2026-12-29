import asyncio

import pytest

from app.cache import InMemoryTTLCache
from app.service import CurriculumService, curriculum_cache_key


@pytest.mark.asyncio
async def test_cache_hit_avoids_second_loader_call():
    calls = 0

    async def loader(course_id):
        nonlocal calls
        calls += 1
        return {"course_id": course_id, "modules": ["one"]}

    service = CurriculumService(InMemoryTTLCache(), loader, ttl_seconds=30)
    first, first_hit = await service.get_curriculum("python")
    second, second_hit = await service.get_curriculum("python")

    assert first == second
    assert first_hit is False
    assert second_hit is True
    assert calls == 1


@pytest.mark.asyncio
async def test_expired_entry_is_loaded_again():
    calls = 0

    async def loader(course_id):
        nonlocal calls
        calls += 1
        return {"version": calls}

    service = CurriculumService(InMemoryTTLCache(), loader, ttl_seconds=1)
    first, _ = await service.get_curriculum("course-a")
    await asyncio.sleep(1.05)
    second, hit = await service.get_curriculum("course-a")

    assert first["version"] == 1
    assert second["version"] == 2
    assert hit is False
    assert calls == 2


def test_cache_key_is_normalized_and_namespaced():
    assert curriculum_cache_key(" AI-101 ") == curriculum_cache_key("ai-101")
    assert curriculum_cache_key("ai-101").startswith("dbert:curriculum:v1:")
