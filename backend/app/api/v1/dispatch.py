"""Dispatch API routes: trucks, rate cards, loads, offers, and trips.

Mutating endpoints support `Idempotency-Key` replay safety, append-only audit events,
server-side pricing snapshots, and independent trip vs settlement status transitions.
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from app.api.deps import CurrentUserDep, DbDep, require_roles
from app.core.audit import record_audit_event
from app.core.idempotency import (
    IdempotencyConflictError,
    IdempotencyKeyHeader,
    compute_request_hash,
    get_idempotent_response,
    save_idempotent_response,
)
from app.core.pricing import calculate_quote
from app.models.entities import (
    GstRule,
    LaneMultiplier,
    LoadRequirement,
    Offer,
    RateCard,
    Trip,
    Truck,
    User,
)
from app.models.enums import (
    GstMechanism,
    LoadStatus,
    OfferStatus,
    SettlementStatus,
    TripStatus,
    UserRole,
)
from app.schemas.dispatch import (
    GstRuleOut,
    LoadCreateIn,
    LoadOut,
    OfferCreateIn,
    OfferOut,
    RateCardCreateIn,
    RateCardOut,
    SettlementStatusUpdateIn,
    TripOut,
    TripStatusUpdateIn,
    TruckCreateIn,
    TruckOut,
)
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

router = APIRouter(tags=["dispatch"])

AdminDep = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
ShipperOrAdminDep = Annotated[User, Depends(require_roles(UserRole.SHIPPER, UserRole.ADMIN))]
DriverDep = Annotated[User, Depends(require_roles(UserRole.DRIVER))]

ALLOWED_TRIP_TRANSITIONS: dict[TripStatus, set[TripStatus]] = {
    TripStatus.CONFIRMED: {TripStatus.PICKUP_ARRIVED, TripStatus.CANCELLED},
    TripStatus.PICKUP_ARRIVED: {TripStatus.IN_TRANSIT, TripStatus.CANCELLED},
    TripStatus.IN_TRANSIT: {TripStatus.DELIVERED},
    TripStatus.DELIVERED: {TripStatus.COMPLETED},
    TripStatus.COMPLETED: set(),
    TripStatus.CANCELLED: set(),
}


async def _check_idempotency(
    db: DbDep,
    *,
    actor_id: UUID,
    key: str | None,
    request_path: str,
    request_hash: str,
) -> JSONResponse | None:
    if not key:
        return None
    try:
        cached = await get_idempotent_response(
            db,
            actor_id=actor_id,
            key=key,
            request_path=request_path,
            request_hash=request_hash,
        )
    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if cached is not None:
        return JSONResponse(status_code=cached.response_status, content=cached.response_body)
    return None


@router.post("/trucks", response_model=TruckOut, status_code=status.HTTP_201_CREATED)
async def create_truck(
    body: TruckCreateIn,
    request: Request,
    admin: AdminDep,
    db: DbDep,
    idem_key: IdempotencyKeyHeader = None,
) -> TruckOut | JSONResponse:
    req_hash = compute_request_hash(body.model_dump(mode="json"))
    replay = await _check_idempotency(
        db, actor_id=admin.id, key=idem_key, request_path=request.url.path, request_hash=req_hash
    )
    if replay is not None:
        return replay

    truck = Truck(
        registration_number=body.registration_number.strip().upper(),
        vehicle_type=body.vehicle_type.strip().lower(),
        capacity_tons=body.capacity_tons,
        owner_id=body.owner_id or admin.id,
        assigned_driver_id=body.assigned_driver_id,
    )
    db.add(truck)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Truck registration already exists or invalid user reference",
        ) from exc

    record_audit_event(
        db,
        actor_id=admin.id,
        entity_type="truck",
        entity_id=truck.id,
        action="truck.created",
        payload={"registration_number": truck.registration_number},
    )
    out = TruckOut.model_validate(truck)
    if idem_key:
        save_idempotent_response(
            db,
            actor_id=admin.id,
            key=idem_key,
            request_path=request.url.path,
            request_hash=req_hash,
            response_status=status.HTTP_201_CREATED,
            response_body=out.model_dump(mode="json"),
        )
    await db.commit()
    return out


@router.get("/trucks", response_model=list[TruckOut])
async def list_trucks(
    _: CurrentUserDep,
    db: DbDep,
    vehicle_type: str | None = None,
) -> list[Truck]:
    stmt = select(Truck).order_by(Truck.created_at.desc())
    if vehicle_type:
        stmt = stmt.where(Truck.vehicle_type == vehicle_type.strip().lower())
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/rate-cards", response_model=RateCardOut, status_code=status.HTTP_201_CREATED)
async def create_rate_card(
    body: RateCardCreateIn,
    request: Request,
    admin: AdminDep,
    db: DbDep,
    idem_key: IdempotencyKeyHeader = None,
) -> RateCardOut | JSONResponse:
    req_hash = compute_request_hash(body.model_dump(mode="json"))
    replay = await _check_idempotency(
        db, actor_id=admin.id, key=idem_key, request_path=request.url.path, request_hash=req_hash
    )
    if replay is not None:
        return replay

    rate_card = RateCard(
        version=body.version.strip(),
        vehicle_type=body.vehicle_type.strip().lower(),
        base_fare_inr=body.base_fare_inr,
        per_km_inr=body.per_km_inr,
        loading_charge_inr=body.loading_charge_inr,
        mileage_km_per_l=body.mileage_km_per_l,
        diesel_price_inr=body.diesel_price_inr,
        toll_per_km_inr=body.toll_per_km_inr,
        driver_bata_per_day_inr=body.driver_bata_per_day_inr,
        fixed_cost_per_trip_inr=body.fixed_cost_per_trip_inr,
        platform_fee_inr=body.platform_fee_inr,
        effective_from=body.effective_from,
    )
    db.add(rate_card)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Rate card version already exists",
        ) from exc

    record_audit_event(
        db,
        actor_id=admin.id,
        entity_type="rate_card",
        entity_id=rate_card.id,
        action="rate_card.created",
        payload={"version": rate_card.version, "vehicle_type": rate_card.vehicle_type},
    )
    out = RateCardOut.model_validate(rate_card)
    if idem_key:
        save_idempotent_response(
            db,
            actor_id=admin.id,
            key=idem_key,
            request_path=request.url.path,
            request_hash=req_hash,
            response_status=status.HTTP_201_CREATED,
            response_body=out.model_dump(mode="json"),
        )
    await db.commit()
    return out


@router.get("/rate-cards", response_model=list[RateCardOut])
async def list_rate_cards(_: CurrentUserDep, db: DbDep) -> list[RateCard]:
    result = await db.execute(
        select(RateCard)
        .where(RateCard.is_active.is_(True))
        .order_by(RateCard.effective_from.desc())
    )
    return list(result.scalars().all())


@router.get("/gst-rules", response_model=list[GstRuleOut])
async def list_gst_rules(_: CurrentUserDep, db: DbDep) -> list[GstRule]:
    result = await db.execute(
        select(GstRule)
        .where(GstRule.is_active.is_(True))
        .order_by(GstRule.cargo_category, GstRule.charge_mechanism)
    )
    return list(result.scalars().all())


@router.post("/loads", response_model=LoadOut, status_code=status.HTTP_201_CREATED)
async def create_load(
    body: LoadCreateIn,
    request: Request,
    actor: ShipperOrAdminDep,
    db: DbDep,
    idem_key: IdempotencyKeyHeader = None,
) -> LoadOut | JSONResponse:
    req_hash = compute_request_hash(body.model_dump(mode="json"))
    replay = await _check_idempotency(
        db, actor_id=actor.id, key=idem_key, request_path=request.url.path, request_hash=req_hash
    )
    if replay is not None:
        return replay

    load = LoadRequirement(
        shipper_id=actor.id,
        pickup_address=body.pickup_address.strip(),
        pickup_lat=body.pickup_lat,
        pickup_lng=body.pickup_lng,
        drop_address=body.drop_address.strip(),
        drop_lat=body.drop_lat,
        drop_lng=body.drop_lng,
        distance_km=body.distance_km,
        vehicle_type=body.vehicle_type.strip().lower(),
        cargo_description=body.cargo_description.strip(),
        cargo_category=body.cargo_category,
        terrain_type=body.terrain_type,
        origin_zone=body.origin_zone.strip().lower(),
        dest_zone=body.dest_zone.strip().lower(),
        weight_tons=body.weight_tons,
        scheduled_pickup_at=body.scheduled_pickup_at,
        status=LoadStatus.OPEN,
    )
    db.add(load)
    await db.flush()
    record_audit_event(
        db,
        actor_id=actor.id,
        entity_type="load",
        entity_id=load.id,
        action="load.created",
        payload={"vehicle_type": load.vehicle_type, "distance_km": str(load.distance_km)},
    )
    out = LoadOut.model_validate(load)
    if idem_key:
        save_idempotent_response(
            db,
            actor_id=actor.id,
            key=idem_key,
            request_path=request.url.path,
            request_hash=req_hash,
            response_status=status.HTTP_201_CREATED,
            response_body=out.model_dump(mode="json"),
        )
    await db.commit()
    return out


@router.get("/loads", response_model=list[LoadOut])
async def list_loads(current_user: CurrentUserDep, db: DbDep) -> list[LoadRequirement]:
    stmt = select(LoadRequirement).order_by(LoadRequirement.created_at.desc())
    if current_user.role == UserRole.SHIPPER:
        stmt = stmt.where(LoadRequirement.shipper_id == current_user.id)
    elif current_user.role == UserRole.DRIVER:
        stmt = stmt.where(LoadRequirement.status.in_([LoadStatus.OPEN, LoadStatus.OFFERED]))
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/offers", response_model=list[OfferOut])
async def list_offers(current_user: CurrentUserDep, db: DbDep) -> list[Offer]:
    stmt = select(Offer).order_by(Offer.created_at.desc())
    if current_user.role == UserRole.DRIVER:
        stmt = stmt.where(Offer.driver_id == current_user.id)
    elif current_user.role == UserRole.SHIPPER:
        stmt = stmt.join(LoadRequirement, Offer.load_id == LoadRequirement.id).where(
            LoadRequirement.shipper_id == current_user.id
        )
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/offers", response_model=OfferOut, status_code=status.HTTP_201_CREATED)
async def create_offer(
    body: OfferCreateIn,
    request: Request,
    actor: ShipperOrAdminDep,
    db: DbDep,
    idem_key: IdempotencyKeyHeader = None,
) -> OfferOut | JSONResponse:
    req_hash = compute_request_hash(body.model_dump(mode="json"))
    replay = await _check_idempotency(
        db, actor_id=actor.id, key=idem_key, request_path=request.url.path, request_hash=req_hash
    )
    if replay is not None:
        return replay

    load = await db.get(LoadRequirement, body.load_id)
    if load is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Load not found")
    if actor.role == UserRole.SHIPPER and load.shipper_id != actor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your load")
    if load.status not in {LoadStatus.OPEN, LoadStatus.OFFERED}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Load is no longer open for offers",
        )

    rate_result = await db.execute(
        select(RateCard)
        .where(RateCard.vehicle_type == load.vehicle_type, RateCard.is_active.is_(True))
        .order_by(RateCard.effective_from.desc())
        .limit(1)
    )
    rate_card = rate_result.scalar_one_or_none()
    if rate_card is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"No active rate card for vehicle type '{load.vehicle_type}'",
        )

    lane: LaneMultiplier | None = None
    if load.origin_zone and load.dest_zone:
        lane_result = await db.execute(
            select(LaneMultiplier)
            .where(
                LaneMultiplier.origin_zone == load.origin_zone,
                LaneMultiplier.dest_zone == load.dest_zone,
                LaneMultiplier.terrain_type == load.terrain_type,
                LaneMultiplier.is_active.is_(True),
            )
            .limit(1)
        )
        lane = lane_result.scalar_one_or_none()

    gst_stmt = select(GstRule).where(
        GstRule.cargo_category == load.cargo_category,
        GstRule.is_active.is_(True),
    )
    if body.gst_mechanism is not None:
        gst_stmt = gst_stmt.where(GstRule.charge_mechanism == body.gst_mechanism)
    else:
        # Default to EXEMPT or RCM when mechanism isn't specified (never overcharges).
        gst_stmt = gst_stmt.where(
            GstRule.charge_mechanism.in_([GstMechanism.EXEMPT, GstMechanism.RCM])
        )
    gst_result = await db.execute(gst_stmt.order_by(GstRule.effective_from.desc()).limit(1))
    gst_rule = gst_result.scalar_one_or_none()

    quoted_amount, breakdown = calculate_quote(
        rate_card,
        load.distance_km,
        lane=lane,
        gst_rule=gst_rule,
        terrain_type=load.terrain_type,
    )
    now = datetime.now(UTC)
    offer = Offer(
        load_id=load.id,
        truck_id=body.truck_id,
        driver_id=body.driver_id,
        rate_card_id=rate_card.id,
        quoted_amount_inr=quoted_amount,
        quote_breakdown=breakdown,
        expires_at=now + timedelta(seconds=body.ttl_seconds),
        status=OfferStatus.PENDING,
    )
    load.status = LoadStatus.OFFERED
    db.add(offer)
    await db.flush()
    record_audit_event(
        db,
        actor_id=actor.id,
        entity_type="offer",
        entity_id=offer.id,
        action="offer.created",
        payload={"load_id": str(load.id), "quoted_amount_inr": str(quoted_amount)},
    )
    out = OfferOut.model_validate(offer)
    if idem_key:
        save_idempotent_response(
            db,
            actor_id=actor.id,
            key=idem_key,
            request_path=request.url.path,
            request_hash=req_hash,
            response_status=status.HTTP_201_CREATED,
            response_body=out.model_dump(mode="json"),
        )
    await db.commit()
    return out


@router.post("/offers/{offer_id}/accept", response_model=TripOut)
async def accept_offer(
    offer_id: UUID,
    request: Request,
    driver: DriverDep,
    db: DbDep,
    idem_key: IdempotencyKeyHeader = None,
) -> TripOut | JSONResponse:
    req_hash = compute_request_hash({"offer_id": str(offer_id)})
    replay = await _check_idempotency(
        db, actor_id=driver.id, key=idem_key, request_path=request.url.path, request_hash=req_hash
    )
    if replay is not None:
        return replay

    now = datetime.now(UTC)
    offer = await db.get(Offer, offer_id)
    if offer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
    if offer.driver_id != driver.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your offer")
    if offer.status != OfferStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Offer cannot be accepted in status '{offer.status}'",
        )
    if offer.expires_at <= now:
        offer.status = OfferStatus.EXPIRED
        await db.commit()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Offer has expired")

    load = await db.get(LoadRequirement, offer.load_id)
    if load is None or load.status not in {LoadStatus.OPEN, LoadStatus.OFFERED}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Load is no longer available",
        )

    offer.status = OfferStatus.ACCEPTED
    load.status = LoadStatus.BOOKED
    await db.execute(
        update(Offer)
        .where(
            Offer.load_id == load.id,
            Offer.id != offer.id,
            Offer.status == OfferStatus.PENDING,
        )
        .values(status=OfferStatus.SUPERSEDED)
    )
    trip = Trip(
        load_id=load.id,
        accepted_offer_id=offer.id,
        shipper_id=load.shipper_id,
        driver_id=offer.driver_id,
        truck_id=offer.truck_id,
        rate_card_id=offer.rate_card_id,
        quoted_amount_inr=offer.quoted_amount_inr,
        quote_breakdown=offer.quote_breakdown,
        trip_status=TripStatus.CONFIRMED,
        settlement_status=SettlementStatus.UNPAID,
    )
    db.add(trip)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another offer was already accepted for this load",
        ) from exc

    record_audit_event(
        db,
        actor_id=driver.id,
        entity_type="trip",
        entity_id=trip.id,
        action="offer.accepted",
        payload={"offer_id": str(offer.id), "load_id": str(load.id)},
    )
    out = TripOut.model_validate(trip)
    if idem_key:
        save_idempotent_response(
            db,
            actor_id=driver.id,
            key=idem_key,
            request_path=request.url.path,
            request_hash=req_hash,
            response_status=status.HTTP_200_OK,
            response_body=out.model_dump(mode="json"),
        )
    await db.commit()
    return out


@router.post("/offers/{offer_id}/decline", response_model=OfferOut)
async def decline_offer(
    offer_id: UUID,
    driver: DriverDep,
    db: DbDep,
) -> Offer:
    offer = await db.get(Offer, offer_id)
    if offer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
    if offer.driver_id != driver.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your offer")
    if offer.status != OfferStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Offer cannot be declined in status '{offer.status}'",
        )
    offer.status = OfferStatus.DECLINED
    record_audit_event(
        db,
        actor_id=driver.id,
        entity_type="offer",
        entity_id=offer.id,
        action="offer.declined",
    )
    await db.commit()
    return offer


@router.get("/trips", response_model=list[TripOut])
async def list_trips(current_user: CurrentUserDep, db: DbDep) -> list[Trip]:
    stmt = select(Trip).order_by(Trip.created_at.desc())
    if current_user.role == UserRole.SHIPPER:
        stmt = stmt.where(Trip.shipper_id == current_user.id)
    elif current_user.role == UserRole.DRIVER:
        stmt = stmt.where(Trip.driver_id == current_user.id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/trips/{trip_id}", response_model=TripOut)
async def get_trip(trip_id: UUID, current_user: CurrentUserDep, db: DbDep) -> Trip:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if current_user.role != UserRole.ADMIN and current_user.id not in {
        trip.shipper_id,
        trip.driver_id,
    }:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your trip")
    return trip


@router.patch("/trips/{trip_id}/status", response_model=TripOut)
async def update_trip_status(
    trip_id: UUID,
    body: TripStatusUpdateIn,
    current_user: CurrentUserDep,
    db: DbDep,
) -> Trip:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if current_user.role != UserRole.ADMIN and current_user.id not in {
        trip.shipper_id,
        trip.driver_id,
    }:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your trip")

    if current_user.role == UserRole.SHIPPER and body.trip_status != TripStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Shippers may only cancel trips before transit",
        )

    allowed = ALLOWED_TRIP_TRANSITIONS[trip.trip_status]
    if body.trip_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invalid transition from '{trip.trip_status}' to '{body.trip_status}'",
        )

    now = datetime.now(UTC)
    previous = trip.trip_status
    trip.trip_status = body.trip_status
    if body.trip_status == TripStatus.IN_TRANSIT:
        trip.started_at = now
    elif body.trip_status == TripStatus.DELIVERED:
        trip.delivered_at = now
    elif body.trip_status == TripStatus.CANCELLED:
        trip.cancelled_at = now

    record_audit_event(
        db,
        actor_id=current_user.id,
        entity_type="trip",
        entity_id=trip.id,
        action="trip.status_changed",
        payload={"from": previous.value, "to": body.trip_status.value},
    )
    await db.commit()
    return trip


@router.patch("/trips/{trip_id}/settlement", response_model=TripOut)
async def update_settlement_status(
    trip_id: UUID,
    body: SettlementStatusUpdateIn,
    admin: AdminDep,
    db: DbDep,
) -> Trip:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")

    previous = trip.settlement_status
    trip.settlement_status = body.settlement_status
    record_audit_event(
        db,
        actor_id=admin.id,
        entity_type="trip",
        entity_id=trip.id,
        action="trip.settlement_changed",
        payload={"from": previous.value, "to": body.settlement_status.value},
    )
    await db.commit()
    return trip
