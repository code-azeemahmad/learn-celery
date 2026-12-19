from celery.result import AsyncResult
from fastapi import FastAPI
from pydantic import BaseModel

from app.celery_app import celery_app
from app.tasks import generate_report

app = FastAPI(title="FastAPI + Celery")


class ReportRequest(BaseModel):
    user_id: int
    report_type: str


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/tasks/reports", status_code=202)
def create_report(request: ReportRequest):
    task = generate_report.delay(
        user_id=request.user_id,
        report_type=request.report_type,
    )
    return {
        "task_id": task.id,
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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
