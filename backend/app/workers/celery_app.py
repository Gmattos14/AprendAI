"""Celery application configuration."""

from celery import Celery

from app.core.config import settings

celery_app = Celery("educai")

celery_app.conf.update(
    broker_url=settings.REDIS_URL,
    result_backend=settings.REDIS_URL.replace("/0", "/1"),
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=300,       # 5 min hard limit
    task_soft_time_limit=240,  # 4 min soft limit
    task_routes={
        "app.workers.tasks.classify_error.*": {"queue": "ai"},
        "app.workers.tasks.generate_reinforcement.*": {"queue": "ai"},
        "app.workers.tasks.generate_report.*": {"queue": "ai"},
        "app.workers.tasks.process_exam.*": {"queue": "default"},
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks(
    [
        "app.workers.tasks.process_exam",
        "app.workers.tasks.classify_error",
        "app.workers.tasks.generate_reinforcement",
        "app.workers.tasks.generate_report",
    ]
)
