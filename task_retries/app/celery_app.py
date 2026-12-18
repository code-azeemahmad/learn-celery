from celery import Celery

celery_app = Celery(
    "my_application",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
    include=["app.tasks"],
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Task tracking
    task_track_started=True,

    # Result expiration: 1 hour
    result_expires=3600,
)