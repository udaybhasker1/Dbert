"""Compare repeated uncached source calls with TTL-cached calls.

Run: python scripts/benchmark.py --requests 100 --source-delay-ms 40
This is a controlled local microbenchmark, not a production-load test.
"""
from __future__ import annotations

import argparse
import asyncio
import statistics
import time
import sys
from pathlib import Path

# Allow direct execution from a source checkout without an editable install.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.cache import InMemoryTTLCache
from app.service import CurriculumService


async def run_case(requests: int, delay_seconds: float, use_cache: bool) -> list[float]:
    async def fake_lms_loader(course_id: str) -> dict:
        await asyncio.sleep(delay_seconds)
        return {"course_id": course_id, "modules": ["intro", "advanced"]}

    cache = InMemoryTTLCache()
    service = CurriculumService(
        cache=cache if use_cache else NoOpCache(),
        loader=fake_lms_loader,
        ttl_seconds=600,
    )
    timings = []
    for _ in range(requests):
        start = time.perf_counter()
        await service.get_curriculum("ai-agent-development")
        timings.append((time.perf_counter() - start) * 1000)
    await cache.close()
    return timings


class NoOpCache:
    async def get(self, key):
        return None

    async def set(self, key, value, ttl_seconds):
        return None

    async def close(self):
        return None


def summarize(label: str, values: list[float]) -> None:
    ordered = sorted(values)
    p95 = ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]
    print(
        f"{label:14} mean={statistics.mean(values):8.2f} ms  "
        f"p50={statistics.median(values):8.2f} ms  p95={p95:8.2f} ms"
    )


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--source-delay-ms", type=float, default=40)
    args = parser.parse_args()
    if args.requests < 1 or args.source_delay_ms < 0:
        parser.error("--requests must be >= 1 and --source-delay-ms must be >= 0")

    delay = args.source_delay_ms / 1000
    uncached = await run_case(args.requests, delay, use_cache=False)
    cached = await run_case(args.requests, delay, use_cache=True)
    summarize("uncached", uncached)
    summarize("TTL cached", cached)
    baseline = statistics.mean(uncached)
    improvement = (1 - statistics.mean(cached) / baseline) * 100 if baseline else 0
    print(f"Mean latency reduction: {improvement:.1f}%")


if __name__ == "__main__":
    asyncio.run(main())
