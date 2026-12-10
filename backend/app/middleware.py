import os
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach standard HTTP security headers to all API responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(self), microphone=()")
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window per-IP rate limiter for sensitive auth and AI endpoints."""

    LIMITED_PREFIXES: Tuple[str, ...] = (
        "/api/auth/login",
        "/api/auth/register",
        "/api/ai/chat",
        "/api/vision/analyse",
    )

    def __init__(self, app, max_requests: int = 30, window_seconds: int = 60) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next) -> Response:
        if os.environ.get("PYTEST_CURRENT_TEST") and request.headers.get("X-Test-RateLimit") != "1":
            return await call_next(request)

        path = request.url.path
        if any(path.startswith(prefix) for prefix in self.LIMITED_PREFIXES):
            client_ip = request.client.host if request.client else "unknown"
            bucket_key = f"{client_ip}:{path}"
            now = time.monotonic()
            q = self._hits[bucket_key]
            while q and (now - q[0]) > self.window_seconds:
                q.popleft()
            if len(q) >= self.max_requests:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please wait a moment and try again."},
                    headers={"Retry-After": str(self.window_seconds)},
                )
            q.append(now)

        return await call_next(request)
