from celery.exceptions import SoftTimeLimitExceeded

from app.celery_app import celery_app


@celery_app.task(
    name="reports.generate",
    soft_time_limit=30,
    time_limit=40,
)
def generate_report(user_id: int, report_type: str):

    try:
        print(f"Generating {report_type} report for {user_id}")

        # Simulate processing
        import time
        time.sleep(5)

        return {
            "user_id": user_id,
            "report_type": report_type,
            "status": "completed",
        }

    except SoftTimeLimitExceeded:
        print("Report generation timed out")
        raise


@celery_app.task(
    name="emails.send",
    ignore_result=True,
)
def send_email(email: str, subject: str):

    print(f"Sending {subject} email to {email}")

    return True