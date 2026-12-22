from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app.api.v1 import auth, dispatch, tracking
from app.core.config import settings
from app.core.db import check_db, dispose_db
from app.core.redis import check_redis, close_redis
from fastapi import FastAPI
from fastapi.responses import JSONResponse


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await close_redis()
    await dispose_db()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Starter API for the owner-operated fleet dispatch product.",
    lifespan=lifespan,
)
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(dispatch.router, prefix=settings.api_prefix)
app.include_router(tracking.router, prefix=settings.api_prefix)


@app.get("/healthz", tags=["health"])
async def healthz() -> dict[str, str]:
    """Liveness endpoint only."""
    return {"status": "ok", "service": "fleet-dispatch-api"}


@app.get("/readyz", tags=["health"])
async def readyz() -> JSONResponse:
    """Dependency-aware readiness endpoint for Postgres and Redis."""
    db_ok = await check_db()
    redis_ok = await check_redis()
    checks = {
        "database": "ok" if db_ok else "unavailable",
        "redis": "ok" if redis_ok else "unavailable",
    }
    ready = db_ok and redis_ok
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "ready" if ready else "degraded", "checks": checks},
    )
