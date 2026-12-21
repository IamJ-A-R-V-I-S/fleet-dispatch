"""ARQ worker entry point. Add real, idempotent jobs here; keep business truth in Postgres."""

from typing import ClassVar

from app.core.config import settings
from arq.connections import RedisSettings


async def scaffold_job(ctx: dict) -> str:
    """Placeholder job proving the worker entry point; safe to remove later."""
    return "worker-ready"


class WorkerSettings:
    functions: ClassVar[list] = [scaffold_job]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
