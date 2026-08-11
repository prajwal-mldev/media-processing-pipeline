from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.config import settings
from app.core.logging import setup_logging
from app.db.database import get_db
import logging

setup_logging()
logger = logging.getLogger(__name__)

from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.config import settings
from app.core.logging import setup_logging
from app.db.database import get_db
import logging

setup_logging()
logger = logging.getLogger(__name__)

from app.api.router import api_router
from app.api.errors import global_exception_handler, APIException, api_exception_handler
from app.api.middleware import RequestIDLoggingMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi import Request
from fastapi.responses import JSONResponse

app = FastAPI(title=settings.PROJECT_NAME, openapi_url=f"{settings.API_V1_STR}/openapi.json")

# Middleware
app.add_middleware(RequestIDLoggingMiddleware)

# Exception Handlers
app.add_exception_handler(Exception, global_exception_handler)
app.add_exception_handler(APIException, api_exception_handler)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    req_id = getattr(request.state, "request_id", None)
    return JSONResponse(
        status_code=422,
        content={"error": "Validation Error", "code": "VALIDATION_ERROR", "details": exc.errors(), "request_id": req_id}
    )

# Routers
app.include_router(api_router, prefix=settings.API_V1_STR)

# We will also expose /health and /readiness at the root so orchestration layers don't need to specify /api/v1/system/health
from app.api import system
app.include_router(system.router, tags=["system"])
