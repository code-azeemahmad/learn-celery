from celery import Celery

celery_app = Celery(
    "my_application",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
    include=["app.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    task_track_started=True,
    result_expires=3600,

    timezone="UTC",

    beat_schedule={
        "cleanup-every-10-seconds": {
            "task": "maintenance.cleanup",
            "schedule": 10.0,
        },
    },
)