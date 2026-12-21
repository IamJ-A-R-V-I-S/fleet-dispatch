from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from app.core.audit import record_audit_event
from app.core.idempotency import (
    IdempotencyConflictError,
    compute_request_hash,
    get_idempotent_response,
    save_idempotent_response,
)
from app.models.entities import AuditEvent, IdempotencyKey


class _FakeResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


def test_request_hash_is_order_independent() -> None:
    h1 = compute_request_hash({"b": 2, "a": 1})
    h2 = compute_request_hash({"a": 1, "b": 2})
    assert h1 == h2
    assert h1 != compute_request_hash({"a": 1, "b": 3})


@pytest.mark.asyncio
async def test_idempotent_replay_returns_stored_response() -> None:
    actor_id = uuid4()
    now = datetime.now(UTC)
    req_hash = compute_request_hash({"load_id": "123"})
    stored = IdempotencyKey(
        id=uuid4(),
        actor_id=actor_id,
        key="idem-key-1234",
        request_path="/v1/offers",
        request_hash=req_hash,
        response_status=201,
        response_body={"id": "abc"},
        expires_at=now + timedelta(hours=1),
    )
    fake_db = SimpleNamespace(execute=AsyncMock(return_value=_FakeResult(stored)))

    hit = await get_idempotent_response(
        fake_db,
        actor_id=actor_id,
        key="idem-key-1234",
        request_path="/v1/offers",
        request_hash=req_hash,
        now=now,
    )
    assert hit is stored


@pytest.mark.asyncio
async def test_idempotent_conflict_on_mismatched_hash_or_path() -> None:
    actor_id = uuid4()
    now = datetime.now(UTC)
    stored = IdempotencyKey(
        id=uuid4(),
        actor_id=actor_id,
        key="idem-key-1234",
        request_path="/v1/offers",
        request_hash=compute_request_hash({"x": 1}),
        response_status=201,
        response_body={"id": "abc"},
        expires_at=now + timedelta(hours=1),
    )
    fake_db = SimpleNamespace(execute=AsyncMock(return_value=_FakeResult(stored)))

    with pytest.raises(IdempotencyConflictError):
        await get_idempotent_response(
            fake_db,
            actor_id=actor_id,
            key="idem-key-1234",
            request_path="/v1/offers",
            request_hash=compute_request_hash({"x": 2}),
            now=now,
        )

    with pytest.raises(IdempotencyConflictError):
        await get_idempotent_response(
            fake_db,
            actor_id=actor_id,
            key="idem-key-1234",
            request_path="/v1/trips",
            request_hash=compute_request_hash({"x": 1}),
            now=now,
        )


@pytest.mark.asyncio
async def test_expired_idempotency_key_is_cleared_and_ignored() -> None:
    actor_id = uuid4()
    now = datetime.now(UTC)
    stored = IdempotencyKey(
        id=uuid4(),
        actor_id=actor_id,
        key="idem-key-old",
        request_path="/v1/offers",
        request_hash=compute_request_hash({"x": 1}),
        response_status=201,
        response_body={"id": "old"},
        expires_at=now - timedelta(seconds=1),
    )
    fake_db = SimpleNamespace(
        execute=AsyncMock(side_effect=[_FakeResult(stored), _FakeResult(None)])
    )

    hit = await get_idempotent_response(
        fake_db,
        actor_id=actor_id,
        key="idem-key-old",
        request_path="/v1/offers",
        request_hash=compute_request_hash({"x": 1}),
        now=now,
    )
    assert hit is None
    assert fake_db.execute.await_count == 2


def test_save_idempotent_response_adds_without_commit() -> None:
    added = []
    fake_db = SimpleNamespace(add=added.append)
    now = datetime.now(UTC)
    record = save_idempotent_response(
        fake_db,
        actor_id=uuid4(),
        key="idem-key-5678",
        request_path="/v1/loads",
        request_hash="abc",
        response_status=201,
        response_body={"ok": True},
        ttl_hours=12,
        now=now,
    )
    assert added == [record]
    assert record.expires_at == now + timedelta(hours=12)


def test_record_audit_event_stages_append_only_entry() -> None:
    added = []
    fake_db = SimpleNamespace(add=added.append)
    entity_id = uuid4()
    event = record_audit_event(
        fake_db,
        entity_type="trip",
        entity_id=entity_id,
        action="trip.confirmed",
        payload={"from": "pending"},
    )
    assert isinstance(event, AuditEvent)
    assert added == [event]
    assert event.entity_id == str(entity_id)
    assert event.actor_id is None
    assert event.payload == {"from": "pending"}
