from datetime import datetime, timezone
import time

from app.celery_app import celery_app


@celery_app.task(name="reports.generate")
def generate_report(user_id: int, report_type: str):
    # Simulate a time-consuming operation.
    time.sleep(5)
    return {
        "user_id": user_id,
        "report_type": report_type,
        "status": "completed",
    }


@celery_app.task(name="maintenance.cleanup_demo")
def cleanup_demo():
    return {
        "message": "Periodic maintenance task executed",
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }
