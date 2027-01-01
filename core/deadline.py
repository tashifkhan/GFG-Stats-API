"""Bound the complete request, including cache and optional enrichment."""

import asyncio
import json
import logging
import time

import httpx
from starlette.responses import JSONResponse

from config import settings
from core.cache_control import _no_store
from core.runtime import RequestState, run_deferred, ssl_context, state

logger = logging.getLogger("gfg")

# Per-phase ceiling for the shared client; the request budget below is the total.
CLIENT_TIMEOUT = 4.0


def route_template(scope) -> str:
    """Route template, never the concrete handle or query string."""
    route = scope.get("route")
    if route is not None:
        return getattr(route, "path", None) or "unmatched"
    template = scope.get("path") or ""
    for name, value in (scope.get("path_params") or {}).items():
        if value:
            template = template.replace(str(value), "{" + name + "}")
    return template or "unmatched"


class RequestDeadlineMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        started = time.monotonic()
        timeout = max(0.05, float(settings.response_timeout))
        response_started = False
        status = 500
        cache = "disabled"

        async def tracked_send(message):
            nonlocal response_started, status, cache
            if message["type"] == "http.response.start":
                response_started = True
                status = message["status"]
                headers = list(message.get("headers", []))
                cache = dict(headers).get(b"x-cache", b"disabled").decode()
                current = state.get()
                if current and current.meta:
                    headers = _no_store(headers)
                    headers.append((
                        b"x-data-state",
                        json.dumps(current.meta, separators=(",", ":")).encode(),
                    ))
                    message["headers"] = headers
            await send(message)

        async with httpx.AsyncClient(
            timeout=min(CLIENT_TIMEOUT, timeout), follow_redirects=True, verify=ssl_context()
        ) as client:
            request_state = RequestState(deadline=started + timeout, client=client)
            token = state.set(request_state)
            try:
                await asyncio.wait_for(self.app(scope, receive, tracked_send), timeout=timeout)
            except asyncio.TimeoutError:
                logger.warning("gfg_request outcome=deadline response_started=%s", response_started)
                if response_started:
                    # Headers are already on the wire; ASGI cannot replace them.
                    raise
                template = route_template(scope)
                endpoint = template.rstrip("/").rsplit("/", 1)[-1]
                response = JSONResponse(
                    status_code=504,
                    content={
                        "error": True,
                        "message": "Request timed out. Please try again later.",
                        "status_code": 504,
                        "endpoint": endpoint,
                    },
                    headers=_no_store({}),
                )
                await response(scope, receive, tracked_send)
            finally:
                await run_deferred(request_state)
                state.reset(token)
                logger.log(
                    logging.WARNING if status >= 500 else logging.INFO,
                    "gfg_request route=%s method=%s status=%d cache=%s elapsed_ms=%d",
                    route_template(scope), scope["method"], status, cache,
                    int((time.monotonic() - started) * 1000),
                )
