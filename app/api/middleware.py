import uuid
import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("app.middleware")

class RequestIDLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 1. Assign Request ID
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = request_id
        
        # 2. Log request startup
        start_time = time.time()
        logger.info(f"request_received: {request.method} {request.url.path} [req_id={request_id}]")
        
        # 3. Process
        try:
            response = await call_next(request)
            # Inject header
            response.headers["X-Request-ID"] = request_id
            
            # Log termination metrics
            duration_ms = (time.time() - start_time) * 1000
            logger.info(f"request_completed: {request.method} {request.url.path} status={response.status_code} duration={duration_ms:.2f}ms [req_id={request_id}]")
            return response
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"request_failed: {request.method} {request.url.path} error={type(e).__name__} duration={duration_ms:.2f}ms [req_id={request_id}]")
            raise e
