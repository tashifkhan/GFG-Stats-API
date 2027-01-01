"""Source cache with request deduplication and stale fallback on failure."""

import asyncio
import hashlib
import time
import uuid

from fastapi import HTTPException

from core.cache import command, get_json, redis_enabled, set_json_if_newer
from core.runtime import defer, once, remaining, state

RELEASE = "if redis.call('GET',KEYS[1])==ARGV[1] then return redis.call('DEL',KEYS[1]) end return 0"
# Kept back from a deferred write so a failed one can still release its lease.
RELEASE_RESERVE = 0.2


def _serve_stale(cached):
    current = state.get()
    if current:
        current.meta["source"] = {"status": "stale", "updatedAt": cached.get("at")}
    return cached.get("data")


async def _store(key, entry, ttl, owner):
    """Write once the response is out. The entry outlives the 10s lease, so the
    lease only has to be released when the write fails."""
    async def write():
        try:
            stored = await asyncio.wait_for(
                set_json_if_newer(key, entry, ttl), max(0.05, remaining() - RELEASE_RESERVE)
            )
        except Exception:  # includes the timeout; the store is optional
            stored = None
        if stored is None and owner:
            await command("eval", RELEASE, 1, key + ":lease", owner)

    await defer(write)


async def source(key, producer, ttl=300, stale_ttl=3600):
    """Serve a cached upstream payload; on failure, prefer stale data to an error."""
    key = "source:v1:" + hashlib.sha256(key.encode()).hexdigest()

    async def load():
        cached = await get_json(key)
        if cached and time.time() - cached.get("at", 0) < ttl:
            return cached.get("data")

        store = redis_enabled()
        owner = uuid.uuid4().hex
        locked = await command("set", key + ":lease", owner, ex=10, nx=True) if store else None
        if store and not locked:
            # Another invocation is already refreshing this key.
            if cached is not None:
                return _serve_stale(cached)
            # Bounded coalescing: a failed cache must not become an unbounded wait.
            for _ in range(3):
                await asyncio.sleep(0.05)
                shared = await get_json(key)
                if shared is not None:
                    return shared.get("data")

        try:
            data = await producer()
        except (HTTPException, TimeoutError):
            if cached is not None:
                return _serve_stale(cached)
            raise
        else:
            await _store(key, {"at": time.time(), "data": data}, stale_ttl, owner if locked else None)
            locked = None
            return data
        finally:
            if locked:
                await command("eval", RELEASE, 1, key + ":lease", owner)

    return await once(key, load)
