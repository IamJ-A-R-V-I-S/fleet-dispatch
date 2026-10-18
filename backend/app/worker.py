"""ARQ worker skeleton. Add real, idempotent jobs here; do not put business truth in Redis."""

from typing import ClassVar

from arq.connections import RedisSettings


async def scaffold_job(ctx: dict) -> str:
    """Placeholder job proving the worker entry point; safe to remove later."""
    return "worker-ready"


class WorkerSettings:
    functions: ClassVar[list] = [scaffold_job]
    redis_settings = RedisSettings(host="redis", port=6379, database=0)
