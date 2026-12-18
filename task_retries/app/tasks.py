from celery.exceptions import Retry

from app.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3)
def send_email(self, email: str):

    try:
        print(f"Sending email to {email}")

        # Simulate an operation that might fail
        raise ConnectionError("Email provider unavailable")

    except ConnectionError as exc:

        raise self.retry(
            exc=exc,
            countdown=10
        )