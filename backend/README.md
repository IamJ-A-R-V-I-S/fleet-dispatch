# Backend

Starter FastAPI service using the agreed Python stack. The only endpoint currently implemented is `/healthz`; it is a liveness check, not proof that Postgres, Redis, notifications, or business flows work.

Install from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements-dev.txt
PYTHONPATH=backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

The API Dockerfile is built from the repository root so it can copy `backend/requirements.txt` and `backend/app`.
