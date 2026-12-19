# Learn Celery with FastAPI & Redis

A hands-on, progressive learning repository covering distributed background task processing in Python using **Celery**, **FastAPI**, **Redis**, and **Docker Compose**—from basic setup to task retries, periodic scheduling, PDF document processing, and multi-queue routing.

## Tech Stack

- **API Framework:** FastAPI + Uvicorn + Pydantic / `pydantic-settings`
- **Task Queue & Scheduler:** Celery + Celery Beat
- **Broker & Result Backend:** Redis
- **Document Processing:** `pypdf`, `python-multipart`
- **Containerization:** Docker & Docker Compose

## Repository Structure

| Directory | Topic | Highlights |
| :--- | :--- | :--- |
| [`celery-learning/`](celery-learning) | Project Skeleton | Minimal FastAPI + Celery directory layout |
| [`professional_setup/`](professional_setup) | Structured Setup | Separated `celery_app.py`, `tasks.py`, and `main.py` with JSON serialization |
| [`task_execution/`](task_execution) | Task Execution | `delay` / `apply_async`, `countdown`, `expires`, `soft_time_limit`, `time_limit`, `ignore_result` |
| [`task_retries/`](task_retries) | Error Handling & Retries | `self.retry()`, `autoretry_for`, `dont_autoretry_for`, exponential backoff, jitter, `acks_late`, SQLite idempotency |
| [`celery_beat/`](celery_beat) | Periodic Scheduling | Celery Beat `beat_schedule`, `/schedule` inspection, and on-demand task triggers |
| [`FastAPI_integration/`](FastAPI_integration) | Production Integration | `pydantic-settings` (`.env` / `.env.docker`), `Dockerfile`, and `compose.yaml` (`redis`, `api`, `worker`, `beat`) |
| [`Celery_project/`](Celery_project) | PDF Document Processor | Async PDF upload (`POST /documents`), `pypdf` extraction, shared `/data` volume, status & result endpoints |
| [`celery_queues/`](celery_queues) | Queues & Task Routing | Centralized `task_routes` (`documents`, `emails`) and isolated `document-worker` / `email-worker` services |

## Prerequisites

- Python 3.12+
- Redis (`localhost:6379` for local runs)
- Docker & Docker Compose (for containerized modules: `FastAPI_integration/`, `Celery_project/`, `celery_queues/`)

## Quick Start

### 1. Local Development

Create and activate a virtual environment from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start Redis, then `cd` into any module directory (for example, `task_retries/` or `celery_beat/`) and run the worker and API server in separate terminals:

```bash
# Terminal 1: Celery worker
celery -A app.celery_app:celery_app worker --loglevel=INFO

# Terminal 2: Celery Beat (for modules with periodic schedules, e.g. celery_beat/)
celery -A app.celery_app:celery_app beat --loglevel=INFO

# Terminal 3: FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open interactive API docs at **http://localhost:8000/docs**.

### 2. Docker Compose (Recommended for Modules 8–10)

For [`FastAPI_integration/`](FastAPI_integration), [`Celery_project/`](Celery_project), and [`celery_queues/`](celery_queues):

```bash
cd Celery_project  # or FastAPI_integration / celery_queues
cp .env.docker.example .env.docker
docker compose up --build -d
```

Useful operational commands:

```bash
docker compose ps
docker compose logs -f worker
docker compose exec worker celery -A app.celery_app:celery_app status
docker compose down
```

## Architecture Overview

```text
Client ──▶ FastAPI (API) ──▶ Redis (Broker) ──▶ Celery Worker(s)
                 │                                     │
                 └────── Poll Status / Result ◀── Redis (Backend)
```

In [`celery_queues/`](celery_queues), tasks are routed to dedicated queues (`documents` and `emails`) so slow PDF extraction never blocks fast email notifications.
