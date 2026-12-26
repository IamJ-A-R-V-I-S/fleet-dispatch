from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import app.main as main_module
import pytest
from app.api.deps import get_current_user
from app.core.db import get_db
from app.models.entities import LoadRequirement, Offer, Trip, User
from app.models.enums import (
    LoadStatus,
    OfferStatus,
    SettlementStatus,
    TripStatus,
    UserRole,
)
from app.worker import (
    WorkerSettings,
    check_cbic_gst_in_session,
    expire_stale_offers_in_session,
)
from fastapi.testclient import TestClient


class _FakeScalars:
    def __init__(self, items):
        self._items = items

    def all(self):
        return self._items


class _FakeResult:
    def __init__(self, items=None, scalar=None):
        self._items = [] if items is None else items
        self._scalar = scalar

    def scalars(self):
        return _FakeScalars(self._items)

    def scalar_one_or_none(self):
        return self._scalar


def _user(role: UserRole) -> User:
    return User(id=uuid4(), phone="+919876543210", full_name=role.value, role=role, is_active=True)


def _trip(shipper_id, driver_id) -> Trip:
    return Trip(
        id=uuid4(),
        load_id=uuid4(),
        accepted_offer_id=uuid4(),
        shipper_id=shipper_id,
        driver_id=driver_id,
        truck_id=uuid4(),
        rate_card_id=uuid4(),
        quoted_amount_inr=Decimal("5000.00"),
        quote_breakdown={},
        trip_status=TripStatus.IN_TRANSIT,
        settlement_status=SettlementStatus.UNPAID,
    )


@pytest.mark.asyncio
async def test_expire_stale_offers_reopens_load_when_none_remain() -> None:
    now = datetime.now(UTC)
    load = LoadRequirement(
        id=uuid4(),
        shipper_id=uuid4(),
        pickup_address="A",
        pickup_lat=Decimal("22.5"),
        pickup_lng=Decimal("88.3"),
        drop_address="B",
        drop_lat=Decimal("23.5"),
        drop_lng=Decimal("87.3"),
        distance_km=Decimal(100),
        vehicle_type="32ft_container",
        cargo_description="Steel",
        weight_tons=Decimal(10),
        scheduled_pickup_at=now,
        status=LoadStatus.OFFERED,
    )
    offer = Offer(
        id=uuid4(),
        load_id=load.id,
        truck_id=uuid4(),
        driver_id=uuid4(),
        rate_card_id=uuid4(),
        quoted_amount_inr=Decimal("5000.00"),
        quote_breakdown={},
        expires_at=now - timedelta(seconds=10),
        status=OfferStatus.PENDING,
    )
    added = []
    fake_db = SimpleNamespace(
        execute=AsyncMock(side_effect=[_FakeResult(items=[offer]), _FakeResult(scalar=None)]),
        get=AsyncMock(return_value=load),
        add=added.append,
        flush=AsyncMock(),
        commit=AsyncMock(),
    )

    stats = await expire_stale_offers_in_session(fake_db, now=now)
    assert stats == {"expired_offers": 1, "reopened_loads": 1}
    assert offer.status == OfferStatus.EXPIRED
    assert load.status == LoadStatus.OPEN
    assert len(added) == 2  # offer.expired + load.reopened_after_offer_expiry
    assert len(WorkerSettings.cron_jobs) == 2


@pytest.mark.asyncio
async def test_cbic_gst_watcher_logs_hash_change_without_mutating_rules() -> None:
    added = []
    fake_db = SimpleNamespace(
        execute=AsyncMock(return_value=_FakeResult(scalar="oldhash")),
        add=added.append,
        flush=AsyncMock(),
        commit=AsyncMock(),
    )
    res = await check_cbic_gst_in_session(fake_db, content_hash="newhash")
    assert res == {"has_new_update": True, "content_hash": "newhash"}
    assert len(added) == 2  # GstSyncLog + AuditEvent


def test_gps_ping_batch_deduplicates_by_client_uuid() -> None:
    driver = _user(UserRole.DRIVER)
    trip = _trip(uuid4(), driver.id)
    dup_id = uuid4()
    new_id = uuid4()
    added = []
    fake_db = SimpleNamespace(
        get=AsyncMock(return_value=trip),
        execute=AsyncMock(return_value=_FakeResult(items=[dup_id])),
        add=added.append,
        commit=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_current_user] = lambda: driver
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            f"/v1/trips/{trip.id}/pings",
            json={
                "pings": [
                    {
                        "client_uuid": str(dup_id),
                        "lat": 22.5726,
                        "lng": 88.3639,
                        "recorded_at": "2026-12-22T10:00:00Z",
                    },
                    {
                        "client_uuid": str(new_id),
                        "lat": 22.58,
                        "lng": 88.37,
                        "recorded_at": "2026-12-22T10:00:30Z",
                    },
                    {
                        "client_uuid": str(new_id),
                        "lat": 22.58,
                        "lng": 88.37,
                        "recorded_at": "2026-12-22T10:00:30Z",
                    },
                ]
            },
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    assert res.json() == {"accepted": 1, "duplicates": 2}
    assert len(added) == 1


def test_sse_feed_streams_trip_snapshot() -> None:
    shipper = _user(UserRole.SHIPPER)
    trip = _trip(shipper.id, uuid4())
    fake_db = SimpleNamespace(execute=AsyncMock(return_value=_FakeResult(items=[trip])))
    main_module.app.dependency_overrides[get_current_user] = lambda: shipper
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).get("/v1/feeds/stream?max_events=1")
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    assert "text/event-stream" in res.headers["content-type"]
    assert "event: trips" in res.text
    assert str(trip.id) in res.text
