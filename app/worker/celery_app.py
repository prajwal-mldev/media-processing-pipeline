from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "media_pipeline",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.worker.tasks"]
)

# Configuration for reliability
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Acks late ensures if worker crashes mid-task, job is retried by another worker
    task_acks_late=True,
    # Prevent jobs from being accepted indefinitely if worker gets stuck
    task_time_limit=300,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True
)
