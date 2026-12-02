"""Redis-backed rate limiting middleware ready for production use."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, enabled: bool, requests: int, window_seconds: int) -> None:
        super().__init__(app)
        self.enabled = enabled
        self.requests = requests
        self.window_seconds = window_seconds

    async def dispatch(self, request: Request, call_next):
        if not self.enabled or request.url.path.startswith(("/docs", "/redoc", "/openapi.json", "/health", "/live", "/ready")):
            return await call_next(request)

        redis_client = getattr(request.app.state, "redis", None)
        if redis_client is None:
            return await call_next(request)

        client_host = request.client.host if request.client else "unknown"
        key = f"rate-limit:{client_host}:{request.url.path}"
        count = await redis_client.incr(key)
        if count == 1:
            await redis_client.expire(key, self.window_seconds)
        if count > self.requests:
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded", "code": "rate_limit_exceeded"})

        return await call_next(request)