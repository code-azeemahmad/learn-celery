from celery.result import AsyncResult
from fastapi import FastAPI
from pydantic import BaseModel

from app.celery_app import celery_app
from app.tasks import send_email

app = FastAPI(title="FastAPI + Celery (Task Retries)")


class EmailRequest(BaseModel):
    email: str


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/tasks/send-email", status_code=202)
def trigger_email(request: EmailRequest):
    task = send_email.delay(email=request.email)
    return {
        "message": "Email scheduled",
        "task_id": task.id,
        "status": "submitted",
    }


@app.get("/tasks/{task_id}")
def get_task_status(task_id: str):
    task_result = AsyncResult(task_id, app=celery_app)

    response = {
        "task_id": task_id,
        "status": task_result.state,
    }

    if task_result.state == "RETRY" and hasattr(task_result.result, "retries"):
        response["retry_count"] = task_result.result.retries
    elif task_result.state == "SUCCESS":
        response["result"] = task_result.result
    elif task_result.state == "FAILURE":
        response["error"] = str(task_result.result)

    return response


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
