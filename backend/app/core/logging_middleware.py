import time
import uuid
import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

logger = logging.getLogger("bloodlife.access")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()

        # Extract client IP
        forwarded = request.headers.get("X-Forwarded-For")
        client_ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "127.0.0.1")

        try:
            response = await call_next(request)
            duration_ms = (time.time() - start_time) * 1000

            logger.info(
                f"[{request_id}] {request.method} {request.url.path} - "
                f"Status: {response.status_code} - "
                f"Client: {client_ip} - "
                f"Duration: {duration_ms:.2f}ms"
            )

            response.headers["X-Request-ID"] = request_id
            return response

        except Exception as exc:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(
                f"[{request_id}] Unhandled error on {request.method} {request.url.path}: {exc} - "
                f"Client: {client_ip} - "
                f"Duration: {duration_ms:.2f}ms",
                exc_info=True
            )
            return JSONResponse(
                status_code=500,
                content={
                    "detail": "An internal server error occurred. Our engineering team has logged the incident.",
                    "request_id": request_id
                },
                headers={"X-Request-ID": request_id}
            )
