from pathlib import Path
from uuid import UUID, uuid4

from celery.result import AsyncResult
from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.celery_app import celery_app
from app.core.config import settings
from app.tasks import process_pdf, send_email

app = FastAPI(title="Celery Document Processor (Queues & Routing)")

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB


class EmailRequest(BaseModel):
    email: str
    subject: str
    message: str


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/documents", status_code=status.HTTP_202_ACCEPTED)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted",
        )

    storage_dir = Path(settings.storage_dir)
    upload_dir = storage_dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    document_id = str(uuid4())
    filename = f"{document_id}.pdf"
    file_path = upload_dir / filename
    total_size = 0

    try:
        with file_path.open("wb") as buffer:
            while chunk := await file.read(CHUNK_SIZE):
                total_size += len(chunk)
                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail="File exceeds 10 MB limit",
                    )
                buffer.write(chunk)
    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file",
        ) from exc
    finally:
        await file.close()

    task = process_pdf.delay(document_id=document_id, filename=filename)

    return {
        "message": "Document uploaded and processing submitted",
        "document_id": document_id,
        "task_id": task.id,
        "queue": "documents",
        "status": "submitted",
    }


@app.post("/emails", status_code=status.HTTP_202_ACCEPTED)
def trigger_email(request: EmailRequest):
    task = send_email.delay(
        email=request.email,
        subject=request.subject,
        message=request.message,
    )
    return {
        "message": "Email task submitted",
        "task_id": task.id,
        "queue": "emails",
        "status": "submitted",
    }


@app.get("/tasks/{task_id}")
def get_task_status(task_id: str):
    result = AsyncResult(task_id, app=celery_app)
    response = {
        "task_id": task_id,
        "status": result.state,
    }

    if result.state == "SUCCESS":
        response["result"] = result.result
    elif result.state == "FAILURE":
        response["error"] = str(result.result)

    return response


@app.get("/documents/{document_id}/result")
def get_document_result(document_id: UUID):
    result_path = Path(settings.storage_dir) / "results" / f"{document_id}.txt"
    if not result_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Processed document result not found",
        )

    return FileResponse(
        path=result_path,
        media_type="text/plain",
        filename=f"{document_id}.txt",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
