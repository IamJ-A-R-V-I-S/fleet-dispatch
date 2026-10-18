from app.core.config import settings
from fastapi import FastAPI

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Starter API for the owner-operated fleet dispatch product.",
)


@app.get("/healthz", tags=["health"])
async def healthz() -> dict[str, str]:
    """Liveness endpoint only; add dependency-aware readiness checks before production."""
    return {"status": "ok", "service": "fleet-dispatch-api"}
