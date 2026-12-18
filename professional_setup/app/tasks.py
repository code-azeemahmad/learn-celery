import time

from app.celery_app import celery_app


@celery_app.task(name="app.tasks.generate_report")
def generate_report(user_id: int, report_type: str):

    print(f"Generating {report_type} report for user {user_id}")

    # Simulate a time-consuming operation
    time.sleep(15)

    report = {
        "user_id": user_id,
        "report_type": report_type,
        "status": "completed",
        "data": {
            "total_orders": 150,
            "total_revenue": 25000,
        },
    }

    return report