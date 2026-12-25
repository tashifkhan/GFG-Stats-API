"""Request-scoped HTTP clients and per-request upstream deduplication."""

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import lru_cache

import httpx

logger = logging.getLogger("gfg")


# Time for store writes when a request used its whole budget. Telemetry still
# has to fit after this and before Vercel's 10s limit.
DEFERRED_GRACE_SECONDS = 0.5


@dataclass
class RequestState:
    deadline: float
    client: httpx.AsyncClient
    tasks: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)
    deferred: list = field(default_factory=list)


state: ContextVar[RequestState | None] = ContextVar("gfg_request_state", default=None)


def remaining(default=6.0):
    """Seconds left in the request budget, or a sane default outside a request."""
    current = state.get()
    return max(0.001, current.deadline - time.monotonic()) if current else default


@lru_cache(maxsize=1)
def ssl_context():
    """Loading the CA bundle is most of the cost of a new client, so do it once."""
    return httpx.create_ssl_context()


async def defer(job):
    """Run ``job`` after the response is sent, or now when outside a request."""
    current = state.get()
    if current is None:
        await job()
    else:
        current.deferred.append(job)


async def run_deferred(current):
    """Finish store writes the caller did not have to wait for."""
    jobs, current.deferred = current.deferred, []
    if not jobs:
        return
    now = time.monotonic()
    current.deadline = max(current.deadline, now + DEFERRED_GRACE_SECONDS)
    try:
        await asyncio.wait_for(
            asyncio.gather(*(job() for job in jobs), return_exceptions=True),
            current.deadline - now,
        )
    except asyncio.TimeoutError:
        logger.warning("deferred store writes timed out count=%s", len(jobs))


@asynccontextmanager
async def http_client():
    """Reuse one connection pool per request; fall back to a short-lived client."""
    current = state.get()
    if current:
        yield current.client
        return
    async with httpx.AsyncClient(timeout=4.0, follow_redirects=True, verify=ssl_context()) as client:
        yield client


async def once(key, producer):
    """Run one producer per request for an identical upstream call."""
    current = state.get()
    if current is None:
        return await producer()
    if key not in current.tasks:
        current.tasks[key] = asyncio.create_task(producer())
    return await current.tasks[key]
