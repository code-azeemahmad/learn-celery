from pathlib import Path

from pypdf import PdfReader

from app.celery_app import celery_app
from app.core.config import settings


@celery_app.task(name="documents.process_pdf")
def process_pdf(document_id: str, filename: str) -> dict:
    """Extract text from an uploaded PDF and save it to shared results storage."""
    storage_dir = Path(settings.storage_dir)
    input_path = storage_dir / "uploads" / filename
    output_path = storage_dir / "results" / f"{document_id}.txt"

    if not input_path.exists():
        raise FileNotFoundError("Uploaded document was not found")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    reader = PdfReader(str(input_path))
    extracted_pages = [page.extract_text() or "" for page in reader.pages]
    extracted_text = "\n\n".join(extracted_pages)

    output_path.write_text(extracted_text, encoding="utf-8")

    return {
        "document_id": document_id,
        "status": "completed",
        "total_pages": len(reader.pages),
        "characters_extracted": len(extracted_text),
        "result_filename": output_path.name,
    }


@celery_app.task(name="notifications.send_email")
def send_email(email: str, subject: str, message: str) -> dict:
    """Send an email notification routed to the emails queue."""
    print(f"Sending email to: {email}")
    print(f"Subject: {subject}")
    print(f"Message: {message}")
    return {
        "status": "sent",
        "email": email,
    }
