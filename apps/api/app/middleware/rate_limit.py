"""Rate limiting middleware using Redis."""

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._local_store: dict[str, list[float]] = {}

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/api/health", "/api/docs", "/api/openapi.json"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        key = f"rate_limit:{client_ip}"

        try:
            from app.redis import redis_client

            current = await redis_client.incr(key)
            if current == 1:
                await redis_client.expire(key, self.window_seconds)
            if current > self.max_requests:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again later."},
                )
        except Exception:
            # Fallback to in-memory rate limiting if Redis is unavailable
            now = time.time()
            if key not in self._local_store:
                self._local_store[key] = []
            self._local_store[key] = [
                t for t in self._local_store[key] if now - t < self.window_seconds
            ]
            if len(self._local_store[key]) >= self.max_requests:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again later."},
                )
            self._local_store[key].append(now)

        return await call_next(request)
