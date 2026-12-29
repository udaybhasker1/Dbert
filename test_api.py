import pytest
from httpx import ASGITransport, AsyncClient

from app.api import app


@pytest.mark.asyncio
async def test_health_and_curriculum_endpoint():
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            health = await client.get("/health")
            first = await client.get("/curriculum/ai-101")
            second = await client.get("/curriculum/ai-101")

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert first.status_code == 200
    assert first.json()["cache"]["hit"] is False
    assert second.json()["cache"]["hit"] is True
