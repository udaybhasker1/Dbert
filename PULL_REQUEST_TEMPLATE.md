## 1. Summary
<!-- What problem does this PR solve? -->
Implements a reusable Redis/TTL cache for repeated curriculum lookups to reduce duplicate LMS source calls during response generation.

## 2. Changes
- Adds an async cache interface, Redis implementation, and in-memory TTL implementation.
- Adds a resilient Redis-to-memory fallback.
- Adds a FastAPI demonstration endpoint and injectable LMS loader.
- Adds a repeatable latency microbenchmark and architecture note.

## 3. Testing
<!-- Commands run and results. Do not claim tests you have not run. -->
- [ ] `pytest -q`
- [ ] `python scripts/benchmark.py --requests 100 --source-delay-ms 40`
- [ ] Manual check: first `/curriculum/{course_id}` request is a miss; second is a hit.
- [ ] Redis-backed path checked with a running Redis instance.

## 4. Checklist
- [ ] Replace the demo `load_curriculum` adapter with the approved LMS data source.
- [ ] Confirm cache key includes all authorization/tenant dimensions relevant to curriculum visibility.
- [ ] Confirm TTL and invalidation policy with maintainers.
- [ ] Update this PR description with `Refs #<this>`.
- [ ] Complete review before the cohort deadline: **2026-12-31**.
