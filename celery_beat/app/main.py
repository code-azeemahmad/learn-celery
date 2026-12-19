from celery.result import AsyncResult
from fastapi import FastAPI

from app.celery_app import celery_app
from app.tasks import cleanup

app = FastAPI(title="FastAPI + Celery Beat (Scheduled Tasks)")


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.get("/schedule")
def get_beat_schedule():
    return {
        name: {
            "task": entry["task"],
            "schedule": str(entry["schedule"]),
        }
        for name, entry in celery_app.conf.beat_schedule.items()
    }


@app.post("/tasks/cleanup", status_code=202)
def trigger_cleanup():
    task = cleanup.delay()
    return {
        "message": "Cleanup task scheduled",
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

    if task_result.state == "SUCCESS":
        response["result"] = task_result.result
    elif task_result.state == "FAILURE":
        response["error"] = str(task_result.result)

    return response


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
