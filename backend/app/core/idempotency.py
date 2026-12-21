"""DB-backed idempotency helpers for replay-safe mutating endpoints.

Call `get_idempotent_response` before mutating state and `save_idempotent_response`
inside the same DB transaction as the mutation so state and cached response commit
atomically.
"""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID

from app.models.entities import IdempotencyKey
from fastapi import Header
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

DEFAULT_IDEMPOTENCY_TTL_HOURS = 24

IdempotencyKeyHeader = Annotated[
    str | None,
    Header(alias="Idempotency-Key", min_length=8, max_length=128),
]


class IdempotencyConflictError(ValueError):
    """Raised when an Idempotency-Key is reused for a different path or request body."""


def compute_request_hash(payload: dict[str, Any] | list[Any] | str | None) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def get_idempotent_response(
    db: AsyncSession,
    *,
    actor_id: UUID,
    key: str,
    request_path: str,
    request_hash: str,
    now: datetime | None = None,
) -> IdempotencyKey | None:
    current = datetime.now(UTC) if now is None else now
    result = await db.execute(
        select(IdempotencyKey).where(
            IdempotencyKey.actor_id == actor_id,
            IdempotencyKey.key == key,
        )
    )
    record = result.scalar_one_or_none()
    if record is None:
        return None
    if record.expires_at <= current:
        await db.execute(
            delete(IdempotencyKey).where(IdempotencyKey.id == record.id)
        )
        return None
    if record.request_path != request_path or record.request_hash != request_hash:
        raise IdempotencyConflictError(
            "Idempotency-Key was already used for a different request"
        )
    return record


def save_idempotent_response(
    db: AsyncSession,
    *,
    actor_id: UUID,
    key: str,
    request_path: str,
    request_hash: str,
    response_status: int,
    response_body: dict[str, Any],
    ttl_hours: int = DEFAULT_IDEMPOTENCY_TTL_HOURS,
    now: datetime | None = None,
) -> IdempotencyKey:
    current = datetime.now(UTC) if now is None else now
    record = IdempotencyKey(
        actor_id=actor_id,
        key=key,
        request_path=request_path,
        request_hash=request_hash,
        response_status=response_status,
        response_body=response_body,
        expires_at=current + timedelta(hours=ttl_hours),
    )
    db.add(record)
    return record
