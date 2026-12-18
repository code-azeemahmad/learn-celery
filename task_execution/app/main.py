from fastapi import FastAPI
from pydantic import BaseModel

from celery.result import AsyncResult

from app.celery_app import celery_app
from app.tasks import generate_report, send_email


app = FastAPI(title="FastAPI + Celery")


class ReportRequest(BaseModel):
    user_id: int
    report_type: str


class EmailRequest(BaseModel):
    email: str
    subject: str


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/tasks/generate-report", status_code=202)
def create_report(request: ReportRequest):

    task = generate_report.delay(
        user_id=request.user_id,
        report_type=request.report_type,
    )

    return {
        "message": "Report generation started",
        "task_id": task.id,
        "status": "submitted",
    }


@app.post("/tasks/send-email", status_code=202)
def trigger_email(request: EmailRequest):

    task = send_email.delay(
        email=request.email,
        subject=request.subject,
    )

    return {
        "message": "Email scheduled",
        "task_id": task.id,
        "status": "submitted",
    }


@app.get("/tasks/{task_id}")
def get_task_status(task_id: str):

    task_result = AsyncResult(
        task_id,
        app=celery_app,
    )

    response = {
        "task_id": task_id,
        "status": task_result.state,
    }

    if task_result.state == "SUCCESS":
        response["result"] = task_result.result

    elif task_result.state == "FAILURE":
        response["error"] = "Task execution failed"

    return response


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
