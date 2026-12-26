**Title:** Why most AI wrappers feel slow (and how we cut our FastAPI + LLM streaming latency to <600ms on Railway)
If you've ever built an educational AI tool or a chatbot using standard Flask/Django monoliths, you’ve probably hit this wall: the user types a query, the model takes 3 to 5 seconds to think, and the entire application thread locks up while waiting for chunked tokens.

As part of my sprint work in the DBERT Technical Incubation Fellowship, I built **Gayatri AI**—an enterprise educational intelligence platform optimized for NCERT curricula. Our main performance bottleneck wasn't the LLM generation itself; it was the synchronous overhead and lack of intelligent caching for repetitive textbook queries.

Here is the exact architecture pattern we used to break the sub-600ms barrier using **FastAPI** and **Redis**.

---

### The Architecture Problem: Monoliths vs. AI Streams

In a traditional setup, handling user state management, database lookups, and downstream LLM requests in a single thread creates massive connection bottlenecks. When 50 concurrent students query the system for the same NCERT science chapter breakdown, hitting the LLM API every single time is a waste of money, compute, and time.

### How We Hit <600ms Latency

We solved this by splitting our infrastructure into two distinct strategies:

**Decoupling User State from LLM Streaming:**

We migrated our core backend to **FastAPI async endpoints**. Instead of blocking the event loop while waiting for external API responses, we used `asyncio` and `StreamingResponse` to push tokens directly to the client as soon as the upstream socket receives them. User session state is managed independently via lightweight Redis hashes, preventing state lockups during heavy streaming sessions.

**Redis Semantic Caching for Frequent NCERT Queries:**

Most students ask variations of the same fundamental questions (*"Explain photosynthesis," "What is Newton's third law"*). We implemented a Redis caching layer that normalizes incoming prompts. If a query matches an existing semantic hash in Redis, the cached response is pulled and streamed instantly—dropping our response time from ~3200ms down to **under 150ms** for cached reads, and capping cold LLM queries at **~580ms** on our Railway deployment.

Here is a conceptual look at how our FastAPI async streaming router handles the payload:

```python

from fastapi import FastAPI, Depends

from fastapi.responses import StreamingResponse

import redis.asyncio as redis

import os

app = FastAPI()

redis_client = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))

async def stream_generator(prompt: str):

# Check cache first

cached_response = await redis_client.get(prompt)

if cached_response:

yield cached_response

return

# Fallback to async LLM stream & cache result

# ... async streaming implementation ...

yield "Streammed token chunk..."

u/app.post("/api/v1/query")

async def handle_query(prompt: str):

return StreamingResponse(stream_generator(prompt), media_type="text/event-stream")

```

---
