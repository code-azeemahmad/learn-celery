from datetime import datetime, timezone

from app.celery_app import celery_app


@celery_app.task(name="maintenance.cleanup")
def cleanup():

    print(
        f"Cleanup executed at "
        f"{datetime.now(timezone.utc).isoformat()}"
    )

    return {
        "status": "completed"
    }