from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.database import get_db
import logging
from .schemas import HealthResponse, ReadinessResponse
import redis
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
def health_check():
    """
    Indicates whether the application process is alive.
    Does not depend on external services.
    """
    return HealthResponse(status="ok")

@router.get("/readiness", response_model=ReadinessResponse)
def readiness_check(db: Session = Depends(get_db)):
    """
    Indicates whether the required dependencies (PostgreSQL, Redis) are available.
    """
    db_status = "ok"
    redis_status = "ok"
    overall_status = "ok"

    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Database readiness check failed: {e}")
        db_status = "error"
        overall_status = "degraded"

    try:
        r = redis.from_url(settings.CELERY_BROKER_URL, socket_timeout=2)
        r.ping()
        r.close()
    except Exception as e:
        logger.error(f"Redis readiness check failed: {e}")
        redis_status = "error"
        overall_status = "degraded"

    return ReadinessResponse(
        status=overall_status,
        database=db_status,
        redis=redis_status
    )
