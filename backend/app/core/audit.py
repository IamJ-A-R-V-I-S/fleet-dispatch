"""Append-only audit event helper.

Events are staged onto the caller's AsyncSession so they commit atomically with the
domain change they describe.
"""

from typing import Any
from uuid import UUID

from app.models.entities import AuditEvent
from sqlalchemy.ext.asyncio import AsyncSession


def record_audit_event(
    db: AsyncSession,
    *,
    entity_type: str,
    entity_id: UUID | str,
    action: str,
    actor_id: UUID | None = None,
    payload: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor_id,
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        payload={} if payload is None else payload,
    )
    db.add(event)
    return event
