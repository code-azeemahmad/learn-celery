# FastAPI + Celery + Redis (Production-Ready Integration)

A modular FastAPI + Celery + Redis setup with environment-based configuration, Celery Beat scheduling, and Docker Compose orchestration.

## Project Structure

```text
FastAPI_integration/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI routes and task status endpoint
│   ├── celery_app.py      # Celery app configuration and Beat schedule
│   ├── tasks.py           # Background and periodic task definitions
│   └── core/
│       ├── __init__.py
│       └── config.py      # Pydantic Settings loaded from .env
├── Dockerfile
├── compose.yaml           # redis, api, worker, and beat services
├── requirements.txt
├── .env.example           # Local environment template
└── .env.docker.example    # Docker Compose environment template
```

## Environment Setup

Copy the example environment files before running:

```bash
cp .env.example .env
cp .env.docker.example .env.docker
```

- **`.env`** uses `redis://localhost:6379/...` for running directly on your machine.
- **`.env.docker`** uses `redis://redis:6379/...` so containers communicate over the Compose network.

## Run with Docker Compose

Start all services (`redis`, `api`, `worker`, `beat`):

```bash
docker compose up --build -d
```

Check service status and logs:

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f worker
docker compose logs -f beat
```

Scale workers or inspect running tasks:

```bash
docker compose up -d --scale worker=2
docker compose exec worker celery -A app.celery_app:celery_app status
docker compose exec worker celery -A app.celery_app:celery_app inspect active
docker compose exec worker celery -A app.celery_app:celery_app inspect stats
```

Gracefully stop workers or shut down the stack:

```bash
docker compose stop worker
docker compose down          # keeps redis_data and beat_data volumes
docker compose down -v       # removes containers and volumes
```

## Run Locally (Without Docker)

Ensure Redis is running on `localhost:6379`, then run each process in a separate terminal from `FastAPI_integration/`:

```bash
pip install -r requirements.txt

# Terminal 1: Celery worker
celery -A app.celery_app:celery_app worker --loglevel=INFO --concurrency=2

# Terminal 2: Celery Beat scheduler (optional, for periodic cleanup_demo)
celery -A app.celery_app:celery_app beat --loglevel=INFO

# Terminal 3: FastAPI server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API Endpoints

Open Swagger UI at **http://localhost:8000/docs**:

- **`GET /`** — Health check (`{"status": "ok"}`).
- **`POST /tasks/reports`** — Submits `reports.generate` and returns `202` with a `task_id`:
  ```json
  {
    "user_id": 101,
    "report_type": "monthly"
  }
  ```
- **`GET /tasks/{task_id}`** — Returns the task state (`PENDING`, `STARTED`, `SUCCESS`, `FAILURE`) and result or error.
