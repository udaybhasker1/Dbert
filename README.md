# DBERT curriculum TTL cache

A small reference implementation for caching repeated curriculum lookups behind FastAPI.

## Requirements
- Python 3.10+
- Redis 7+ for shared cache mode (optional for local development)

## Install and run
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.api:app --reload
```

Visit `http://127.0.0.1:8000/docs`. Request `/curriculum/ai-101` twice: the first response has `cache.hit=false`, the second `true`.

## Redis mode
Set `REDIS_URL=redis://localhost:6379/0` and optionally `CACHE_TTL_SECONDS=300` before starting the app. Without `REDIS_URL`, the app uses an in-memory TTL cache.

## Verify
```bash
pytest -q
python scripts/benchmark.py --requests 100 --source-delay-ms 40
```

## Important integration note
The included `load_curriculum` function returns demo data. Connect it to the approved LMS repository/service method before merging into a live DBERT environment. Do not assume the public websites expose a supported curriculum API.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [the PR template](.github/PULL_REQUEST_TEMPLATE.md).

## Issue and deadline
PR description must include `Refs #<this>` with the actual issue number. Cohort deadline: **2026-12-31**.
