import sqlite3
from pathlib import Path

from app.celery_app import celery_app

DB_PATH = Path(__file__).resolve().parent.parent / "idempotency.db"


class TemporaryEmailError(Exception):
    """Email provider temporarily unavailable."""


class PermanentEmailError(Exception):
    """Email request cannot be processed."""


class TemporaryProviderError(Exception):
    """External AI provider temporarily unavailable."""


def _init_idempotency_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                amount INTEGER NOT NULL
            )
            """
        )


def email_provider_send(
    email: str,
    subject: str,
    simulate_temporary_error: bool = False,
) -> bool:
    """Simulated external email provider integration."""
    if simulate_temporary_error:
        raise TemporaryEmailError("Email provider temporarily unavailable (HTTP 503)")
    print(f"Sent '{subject}' email to {email}")
    return True


# 1. Understanding task failures
@celery_app.task(name="math.divide")
def divide(a: int, b: int) -> float:
    """Raises ZeroDivisionError on b=0 so Celery marks the task as FAILURE."""
    return a / b


# 2. Manual retries using self.retry() and bind=True
@celery_app.task(bind=True, name="emails.send_manual", max_retries=3)
def send_email_manual(self, email: str) -> dict:
    """Retries ConnectionError manually up to 3 times with a 10s countdown."""
    try:
        print(f"[Attempt {self.request.retries + 1}] Sending email to {email}")
        raise ConnectionError("Email provider unavailable")
    except ConnectionError as exc:
        raise self.retry(exc=exc, countdown=10)


# 3, 4, 5 & 8. Automatic retries, exponential backoff, max delay, jitter, and permanent error exclusion
@celery_app.task(
    bind=True,
    name="emails.send",
    autoretry_for=(TemporaryEmailError,),
    dont_autoretry_for=(PermanentEmailError,),
    retry_kwargs={"max_retries": 5},
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
)
def send_email(
    self,
    email: str,
    subject: str,
    simulate_temporary_error: bool = False,
) -> dict:
    """Reliable email delivery task."""
    if "@" not in email:
        raise PermanentEmailError("Invalid email address")

    print(f"[Attempt {self.request.retries + 1}] Sending '{subject}' to {email}")
    email_provider_send(
        email=email,
        subject=subject,
        simulate_temporary_error=simulate_temporary_error,
    )

    return {
        "email": email,
        "subject": subject,
        "status": "sent",
        "retries": self.request.retries,
    }


# 5. Retrying only transient external AI provider errors
@celery_app.task(
    bind=True,
    name="ai.process_request",
    autoretry_for=(TemporaryProviderError,),
    retry_kwargs={"max_retries": 4},
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
)
def process_ai_request(
    self,
    document_id: int,
    simulate_temporary_error: bool = False,
) -> dict:
    """Retries only TemporaryProviderError with exponential backoff and jitter."""
    print(f"[Attempt {self.request.retries + 1}] Processing document {document_id}")
    if simulate_temporary_error:
        raise TemporaryProviderError("AI provider returned HTTP 503")

    return {
        "document_id": document_id,
        "status": "completed",
        "retries": self.request.retries,
    }


# 6 & 7. Late acknowledgment (acks_late=True) + Idempotency via unique payment_id
@celery_app.task(
    bind=True,
    name="payments.charge_customer",
    acks_late=True,
    autoretry_for=(ConnectionError,),
    retry_kwargs={"max_retries": 3},
    retry_backoff=True,
)
def charge_customer(
    self,
    customer_id: int,
    payment_id: str,
    amount: int = 100,
) -> dict:
    """Idempotent payment task preventing duplicate charges across retries/redeliveries."""
    _init_idempotency_db()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO payments (payment_id, customer_id, amount)
            VALUES (?, ?, ?)
            """,
            (payment_id, customer_id, amount),
        )
        already_processed = cursor.rowcount == 0

    return {
        "customer_id": customer_id,
        "payment_id": payment_id,
        "amount": amount,
        "status": "already_charged" if already_processed else "charged",
    }
