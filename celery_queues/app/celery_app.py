from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "document_processor",
    broker=settings.redis_url,
    backend=settings.celery_result_backend,
    include=["app.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    result_expires=3600,
    timezone=settings.celery_timezone,
    enable_utc=True,
    task_routes={
        "documents.process_pdf": {
            "queue": "documents",
        },
        "notifications.send_email": {
            "queue": "emails",
        },
    },
)
