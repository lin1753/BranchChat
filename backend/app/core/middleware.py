"""Request logging middleware."""

import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import logger


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging request metrics."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Process request and log metrics."""
        start_time = time.time()

        # Get request info
        method = request.method
        path = request.url.path
        query = str(request.query_params) if request.query_params else ""

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            status_code = 500
            raise
        finally:
            # Calculate duration
            duration = time.time() - start_time

            # Log request details
            logger.info(
                f"{method} {path}{'?' + query if query else ''} "
                f"- {status_code} - {duration:.3f}s"
            )

        return response
