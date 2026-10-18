# Fleet Dispatch

A starter monorepo for a private, owner-operated truck-fleet dispatch product in India. The initial target is approximately 40 owned trucks, with a single Flutter app for shipper and driver roles and one API/backend deployment.

> **Status (2026-10-18): scaffold only.** The original Drive folder contains the product/design package, SQL and deployment drafts, estimator, and backlog. It does **not** contain a working Flutter app or API implementation. This repository adds a small starting skeleton; it is not production-ready.

## Decisions we are carrying forward

- One Flutter application, with shipper and driver build flavours; role authorization comes from the server-issued token, not a client toggle.
- FastAPI + SQLAlchemy async + Alembic + Pydantic v2.
- PostgreSQL 16 + PostGIS is the source of truth; Redis 7 + ARQ is for background jobs and ephemeral coordination.
- Docker Compose on a VPS for the first release. No Kubernetes, Kafka, microservices, or TimescaleDB at this scale.
- Caddy for HTTPS/reverse proxy; Cloudflare for DNS/proxy; Cloudflare R2 (or equivalent) for POD media and off-site backups.
- Trip status and settlement status are independent. All state-changing actions need idempotency and database-side concurrency protection.
- Driver location runs only for an active driver trip via a foreground service. Never request `ACCESS_BACKGROUND_LOCATION`; never store POD images on the VPS disk.

See [`docs/START_HERE.md`](docs/START_HERE.md) for the full handoff record and [`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md) before using any inherited artifacts.

## Local backend quick start

Requirements: Python 3.12+, Docker Engine with the Compose plugin.

```bash
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements-dev.txt
docker compose up -d db redis
PYTHONPATH=backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

In another terminal:

```bash
. .venv/bin/activate
PYTHONPATH=backend pytest backend/tests -q
```

The API's starter liveness endpoint is `http://127.0.0.1:8080/healthz`; the docs page is `http://127.0.0.1:8080/docs`.

To stop local services without deleting local database data:

```bash
docker compose down
```

`docker compose down -v` **deletes** the local Postgres/Redis volumes. Do not use it unless you intend to reset local data.

## Repository map

```text
backend/        FastAPI API and ARQ worker skeleton
mobile/         Flutter app shell and flavour/setup notes
infra/          production Compose/Caddy examples and VPS runbook
scripts/        repo sanity checks and ops helpers
docs/           project context, decisions, roadmap, security, operations
.github/        CI workflow
```

## Current milestone

**P0 — foundation.** First confirm the inherited database schema against real PostgreSQL 16 + PostGIS, resolve the issues recorded in `docs/KNOWN_ISSUES.md`, then add migrations and the first API/mobile feature. Do not mark the project ready based only on a grammar parse or a green static self-check.

## Publish to GitHub

The workspace package is Git-ready but is not a remote GitHub repository. Follow [`docs/PUBLISH_TO_GITHUB.md`](docs/PUBLISH_TO_GITHUB.md) to create a private repository and push this starter. Never commit `.env`, service-account keys, payment credentials, or driver personal data.
