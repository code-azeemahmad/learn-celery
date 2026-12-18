from celery.result import AsyncResult
from fastapi import FastAPI
from pydantic import BaseModel

from app.celery_app import celery_app
from app.tasks import (
    charge_customer,
    divide,
    process_ai_request,
    send_email,
    send_email_manual,
)

app = FastAPI(title="FastAPI + Celery (Module 6: Error Handling & Retries)")


class DivideRequest(BaseModel):
    a: int
    b: int


class ManualEmailRequest(BaseModel):
    email: str


class EmailRequest(BaseModel):
    email: str
    subject: str
    simulate_temporary_error: bool = False


class AIRequest(BaseModel):
    document_id: int
    simulate_temporary_error: bool = False


class ChargeRequest(BaseModel):
    customer_id: int
    payment_id: str
    amount: int = 100


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/tasks/divide", status_code=202)
def trigger_divide(request: DivideRequest):
    task = divide.delay(a=request.a, b=request.b)
    return {
        "message": "Division task submitted",
        "task_id": task.id,
        "status": "submitted",
    }


@app.post("/tasks/send-email-manual", status_code=202)
def trigger_manual_email(request: ManualEmailRequest):
    task = send_email_manual.delay(email=request.email)
    return {
        "message": "Manual-retry email scheduled",
        "task_id": task.id,
        "status": "submitted",
    }


@app.post("/tasks/send-email", status_code=202)
def trigger_email(request: EmailRequest):
    task = send_email.delay(
        email=request.email,
        subject=request.subject,
        simulate_temporary_error=request.simulate_temporary_error,
    )
    return {
        "message": "Email scheduled",
        "task_id": task.id,
        "status": "submitted",
    }


@app.post("/tasks/process-ai", status_code=202)
def trigger_ai_request(request: AIRequest):
    task = process_ai_request.delay(
        document_id=request.document_id,
        simulate_temporary_error=request.simulate_temporary_error,
    )
    return {
        "message": "AI request scheduled",
        "task_id": task.id,
        "status": "submitted",
    }


@app.post("/tasks/charge-customer", status_code=202)
def trigger_charge(request: ChargeRequest):
    task = charge_customer.delay(
        customer_id=request.customer_id,
        payment_id=request.payment_id,
        amount=request.amount,
    )
    return {
        "message": "Charge scheduled",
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
