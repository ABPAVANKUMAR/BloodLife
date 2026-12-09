import time
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

class RateLimiterMiddleware(BaseHTTPMiddleware):
    instance = None

    def __init__(self, app):
        super().__init__(app)
        RateLimiterMiddleware.instance = self
        # Store: client_ip -> route_category -> list of request timestamps
        self.history: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))

        # Rules: category -> (max_requests, window_seconds)
        self.rules = {
            "auth": (10, 60),
            "register": (5, 900),
            "verification": (10, 60),
            "resend_verification": (5, 3600),
            "emergency": (15, 60), # 15 req / min for emergency broadcasts
            "general": (180, 60),  # 180 req / min for general usage
        }

    @classmethod
    def reset(cls):
        if cls.instance:
            cls.instance.history.clear()

    def _get_category(self, path: str, method: str) -> str:
        if path.startswith("/api/auth/register"):
            return "register"
        if path.startswith("/api/auth/resend-verification"):
            return "resend_verification"
        if path.startswith("/api/auth/verify-email"):
            return "verification"
        if path.startswith("/api/auth/login") or path.startswith("/api/auth/forgot-password") or path.startswith("/api/auth/reset-password"):
            return "auth"
        if path.startswith("/api/requests") and method == "POST":
            return "emergency"
        return "general"

    async def dispatch(self, request: Request, call_next):
        # Exclude documentation and health check endpoints
        path = request.url.path
        if path in ("/api/health", "/", "/docs", "/openapi.json", "/redoc") or path.startswith("/docs"):
            return await call_next(request)

        # Get client IP (support reverse proxies like Vercel / Nginx)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            client_ip = forwarded.split(",")[0].strip()
        else:
            client_ip = request.client.host if request.client else "127.0.0.1"

        category = self._get_category(path, request.method)
        max_requests, window_seconds = self.rules[category]

        now = time.time()
        cutoff = now - window_seconds

        # Clean old timestamps
        timestamps = [t for t in self.history[client_ip][category] if t > cutoff]
        self.history[client_ip][category] = timestamps

        if len(timestamps) >= max_requests:
            retry_after = int(window_seconds - (now - timestamps[0])) + 1
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please wait before making more requests to protect system integrity.",
                    "category": category,
                    "retry_after_seconds": max(1, retry_after)
                },
                headers={
                    "Retry-After": str(max(1, retry_after)),
                    "X-RateLimit-Limit": str(max_requests),
                    "X-RateLimit-Remaining": "0"
                }
            )

        # Record this request
        self.history[client_ip][category].append(now)

        response = await call_next(request)
        remaining = max_requests - len(self.history[client_ip][category])
        response.headers["X-RateLimit-Limit"] = str(max_requests)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        return response
