# Curriculum response caching — architecture note

## Problem
Repeated curriculum reads can invoke the same LMS/source lookup while an LLM response is being streamed. The extra synchronous or awaited source work adds avoidable latency.

## Proposed flow
1. API receives `GET /curriculum/{course_id}`.
2. `CurriculumService` builds a versioned, normalized cache key.
3. It checks Redis. A hit returns the serialized curriculum immediately.
4. On a miss, the configured LMS loader fetches the authoritative curriculum.
5. Successful results are JSON-serialized into Redis with a configurable TTL.
6. If Redis is unavailable, `ResilientCache` switches to a process-local TTL cache so requests can continue.

## Boundaries and integration
- `app/api.py::load_curriculum` is deliberately a demo adapter. Replace it with the authenticated LMS/database read; do not scrape or assume undocumented LMS endpoints.
- Cache only data safe to share among callers. If curriculum output varies by user, tenant, permissions, locale, or cohort, include those dimensions in `curriculum_cache_key` before enabling shared caching.
- Keep the key version (`v1`) so schema changes can invalidate old entries.
- Choose TTL based on how often curriculum content changes. Five minutes is only a starting default.
- In multi-worker production deployments, Redis is the shared cache. The in-memory fallback is per process and is a resilience measure, not a consistency layer.
- Consider explicit invalidation on curriculum edits and metrics for hit rate, miss rate, Redis errors, and source latency.

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e '.[dev]'
uvicorn app.api:app --reload
```
Open `/docs` and call `/curriculum/ai-101`. First response is a miss; the next is a hit.

## Run with Redis
Start Redis locally, copy `.env.example` to `.env`, and export `REDIS_URL` and `CACHE_TTL_SECONDS` in the shell before starting Uvicorn. Example:
```bash
docker run --rm -p 6379:6379 redis:7-alpine
# Linux/macOS
export REDIS_URL=redis://localhost:6379/0
# PowerShell
$env:REDIS_URL="redis://localhost:6379/0"
uvicorn app.api:app --reload
```

## Benchmark and tests
```bash
python scripts/benchmark.py --requests 100 --source-delay-ms 40
pytest -q
```
The benchmark uses a deterministic simulated LMS delay to compare repeated calls with and without TTL caching. It is a microbenchmark, not a claim about production DBERT latency.
