from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import app.main as main_module
from app.api.deps import get_current_user
from app.core.db import get_db
from app.core.idempotency import compute_request_hash
from app.core.pricing import calculate_quote
from app.models.entities import (
    IdempotencyKey,
    LoadRequirement,
    Offer,
    RateCard,
    Trip,
    User,
)
from app.models.enums import (
    LoadStatus,
    OfferStatus,
    SettlementStatus,
    TripStatus,
    UserRole,
)
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError


class _FakeResult:
    def __init__(self, value=None):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


def _user(role: UserRole) -> User:
    return User(id=uuid4(), phone="+919876543210", full_name=role.value, role=role, is_active=True)


def _rate_card() -> RateCard:
    return RateCard(
        id=uuid4(),
        version="v1",
        vehicle_type="32ft_container",
        base_fare_inr=Decimal("2500.00"),
        per_km_inr=Decimal("42.50"),
        loading_charge_inr=Decimal("800.00"),
        effective_from=datetime.now(UTC),
        is_active=True,
    )


def _trip(shipper_id, driver_id, status: TripStatus = TripStatus.CONFIRMED) -> Trip:
    return Trip(
        id=uuid4(),
        load_id=uuid4(),
        accepted_offer_id=uuid4(),
        shipper_id=shipper_id,
        driver_id=driver_id,
        truck_id=uuid4(),
        rate_card_id=uuid4(),
        quoted_amount_inr=Decimal("7550.00"),
        quote_breakdown={"total_inr": "7550.00"},
        trip_status=status,
        settlement_status=SettlementStatus.UNPAID,
    )


def test_calculate_quote_math_and_snapshot() -> None:
    rc = _rate_card()
    total, breakdown = calculate_quote(rc, Decimal("100.5"))
    # 2500 + (100.5 * 42.50 = 4271.25) + 800 = 7571.25
    assert total == Decimal("7571.25")
    assert breakdown["rate_card_version"] == "v1"
    assert breakdown["total_inr"] == "7571.25"
    assert breakdown["currency"] == "INR"


def test_create_load_replays_cached_idempotent_response() -> None:
    shipper = _user(UserRole.SHIPPER)
    payload = {
        "pickup_address": "Kolkata Hub",
        "pickup_lat": 22.5726,
        "pickup_lng": 88.3639,
        "drop_address": "Durgapur Plant",
        "drop_lat": 23.5204,
        "drop_lng": 87.3119,
        "distance_km": 170.0,
        "vehicle_type": "32ft_container",
        "cargo_description": "Steel coils",
        "weight_tons": 12.5,
        "scheduled_pickup_at": "2026-12-22T10:00:00Z",
    }
    cached_body = {"id": str(uuid4()), "status": "open", "cached": True}
    req_hash = compute_request_hash(
        {
            **payload,
            "pickup_lat": "22.5726",
            "pickup_lng": "88.3639",
            "drop_lat": "23.5204",
            "drop_lng": "87.3119",
            "distance_km": "170.0",
            "weight_tons": "12.5",
        }
    )
    stored = IdempotencyKey(
        id=uuid4(),
        actor_id=shipper.id,
        key="idem-load-1234",
        request_path="/v1/loads",
        request_hash=req_hash,
        response_status=201,
        response_body=cached_body,
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    added = []
    fake_db = SimpleNamespace(
        execute=AsyncMock(return_value=_FakeResult(stored)),
        add=added.append,
        flush=AsyncMock(),
        commit=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_current_user] = lambda: shipper
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(
            "/v1/loads", json=payload, headers={"Idempotency-Key": "idem-load-1234"}
        )
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 201
    assert res.json() == cached_body
    assert added == []


def test_accept_offer_creates_trip_with_quote_snapshot_and_unpaid_settlement() -> None:
    driver = _user(UserRole.DRIVER)
    shipper = _user(UserRole.SHIPPER)
    load = LoadRequirement(
        id=uuid4(),
        shipper_id=shipper.id,
        pickup_address="A",
        pickup_lat=Decimal("22.5"),
        pickup_lng=Decimal("88.3"),
        drop_address="B",
        drop_lat=Decimal("23.5"),
        drop_lng=Decimal("87.3"),
        distance_km=Decimal(100),
        vehicle_type="32ft_container",
        cargo_description="Goods",
        weight_tons=Decimal(10),
        scheduled_pickup_at=datetime.now(UTC),
        status=LoadStatus.OFFERED,
    )
    offer = Offer(
        id=uuid4(),
        load_id=load.id,
        truck_id=uuid4(),
        driver_id=driver.id,
        rate_card_id=uuid4(),
        quoted_amount_inr=Decimal("7550.00"),
        quote_breakdown={"total_inr": "7550.00"},
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
        status=OfferStatus.PENDING,
    )
    added = []

    async def _get(model, ident):
        if model is Offer and ident == offer.id:
            return offer
        if model is LoadRequirement and ident == load.id:
            return load
        return None

    async def _flush():
        for obj in added:
            if isinstance(obj, Trip) and obj.id is None:
                obj.id = uuid4()

    fake_db = SimpleNamespace(
        get=AsyncMock(side_effect=_get),
        execute=AsyncMock(return_value=_FakeResult(None)),
        add=added.append,
        flush=AsyncMock(side_effect=_flush),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_current_user] = lambda: driver
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(f"/v1/offers/{offer.id}/accept")
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["trip_status"] == "confirmed"
    assert body["settlement_status"] == "unpaid"
    assert body["quoted_amount_inr"] == "7550.00"
    assert offer.status == OfferStatus.ACCEPTED
    assert load.status == LoadStatus.BOOKED


def test_accept_offer_maps_race_integrity_error_to_409() -> None:
    driver = _user(UserRole.DRIVER)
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
        cargo_description="Goods",
        weight_tons=Decimal(10),
        scheduled_pickup_at=datetime.now(UTC),
        status=LoadStatus.OFFERED,
    )
    offer = Offer(
        id=uuid4(),
        load_id=load.id,
        truck_id=uuid4(),
        driver_id=driver.id,
        rate_card_id=uuid4(),
        quoted_amount_inr=Decimal("7550.00"),
        quote_breakdown={"total_inr": "7550.00"},
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
        status=OfferStatus.PENDING,
    )
    fake_db = SimpleNamespace(
        get=AsyncMock(side_effect=lambda m, i: offer if m is Offer else load),
        execute=AsyncMock(return_value=_FakeResult(None)),
        add=lambda _: None,
        flush=AsyncMock(side_effect=IntegrityError("stmt", {}, Exception("unique violation"))),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_current_user] = lambda: driver
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(f"/v1/offers/{offer.id}/accept")
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 409
    assert fake_db.rollback.await_count == 1


def test_accept_expired_offer_returns_409() -> None:
    driver = _user(UserRole.DRIVER)
    offer = Offer(
        id=uuid4(),
        load_id=uuid4(),
        truck_id=uuid4(),
        driver_id=driver.id,
        rate_card_id=uuid4(),
        quoted_amount_inr=Decimal("5000.00"),
        quote_breakdown={},
        expires_at=datetime.now(UTC) - timedelta(seconds=5),
        status=OfferStatus.PENDING,
    )
    fake_db = SimpleNamespace(
        get=AsyncMock(return_value=offer),
        commit=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_current_user] = lambda: driver
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = TestClient(main_module.app).post(f"/v1/offers/{offer.id}/accept")
    finally:
        main_module.app.dependency_overrides.clear()

    assert res.status_code == 409
    assert offer.status == OfferStatus.EXPIRED


def test_trip_status_rejects_invalid_jump_and_keeps_settlement_independent() -> None:
    driver = _user(UserRole.DRIVER)
    shipper = _user(UserRole.SHIPPER)
    admin = _user(UserRole.ADMIN)
    trip = _trip(shipper.id, driver.id, status=TripStatus.CONFIRMED)
    fake_db = SimpleNamespace(
        get=AsyncMock(return_value=trip),
        add=lambda _: None,
        commit=AsyncMock(),
    )
    main_module.app.dependency_overrides[get_db] = lambda: fake_db
    main_module.app.dependency_overrides[get_current_user] = lambda: driver
    try:
        bad = TestClient(main_module.app).patch(
            f"/v1/trips/{trip.id}/status", json={"trip_status": "completed"}
        )
        assert bad.status_code == 409

        good = TestClient(main_module.app).patch(
            f"/v1/trips/{trip.id}/status", json={"trip_status": "pickup_arrived"}
        )
        assert good.status_code == 200
        assert trip.trip_status == TripStatus.PICKUP_ARRIVED
        assert trip.settlement_status == SettlementStatus.UNPAID

        main_module.app.dependency_overrides[get_current_user] = lambda: admin
        paid = TestClient(main_module.app).patch(
            f"/v1/trips/{trip.id}/settlement", json={"settlement_status": "paid"}
        )
        assert paid.status_code == 200
        assert trip.trip_status == TripStatus.PICKUP_ARRIVED
        assert trip.settlement_status == SettlementStatus.PAID
    finally:
        main_module.app.dependency_overrides.clear()
