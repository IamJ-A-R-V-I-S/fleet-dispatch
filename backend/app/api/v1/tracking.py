"""GPS ping batch ingestion and SSE live trip feed (`/v1/feeds/stream`)."""

import asyncio
import json
from collections.abc import AsyncIterator
from uuid import UUID

from app.api.deps import CurrentUserDep, DbDep
from app.models.entities import GpsPing, Trip
from app.models.enums import UserRole
from app.schemas.tracking import GpsPingBatchIn, GpsPingBatchOut, GpsPingOut
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select

router = APIRouter(tags=["tracking"])


@router.post("/trips/{trip_id}/pings", response_model=GpsPingBatchOut)
async def ingest_gps_pings(
    trip_id: UUID,
    body: GpsPingBatchIn,
    current_user: CurrentUserDep,
    db: DbDep,
) -> GpsPingBatchOut:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if current_user.role != UserRole.ADMIN and current_user.id != trip.driver_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the assigned driver or admin can upload GPS pings",
        )

    incoming_ids = [ping.client_uuid for ping in body.pings]
    existing_result = await db.execute(
        select(GpsPing.client_uuid).where(GpsPing.client_uuid.in_(incoming_ids))
    )
    seen_ids = set(existing_result.scalars().all())

    accepted = 0
    duplicates = 0
    for ping in body.pings:
        if ping.client_uuid in seen_ids:
            duplicates += 1
            continue
        seen_ids.add(ping.client_uuid)
        db.add(
            GpsPing(
                client_uuid=ping.client_uuid,
                trip_id=trip.id,
                driver_id=trip.driver_id,
                lat=ping.lat,
                lng=ping.lng,
                speed_kmh=ping.speed_kmh,
                accuracy_m=ping.accuracy_m,
                is_mocked=ping.is_mocked,
                recorded_at=ping.recorded_at,
            )
        )
        accepted += 1

    if accepted:
        await db.commit()
    return GpsPingBatchOut(accepted=accepted, duplicates=duplicates)


@router.get("/trips/{trip_id}/pings", response_model=list[GpsPingOut])
async def list_trip_pings(
    trip_id: UUID,
    current_user: CurrentUserDep,
    db: DbDep,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[GpsPing]:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if current_user.role != UserRole.ADMIN and current_user.id not in {
        trip.shipper_id,
        trip.driver_id,
    }:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your trip")

    result = await db.execute(
        select(GpsPing)
        .where(GpsPing.trip_id == trip_id)
        .order_by(GpsPing.recorded_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


@router.get("/feeds/stream")
async def stream_trip_feed(
    current_user: CurrentUserDep,
    db: DbDep,
    interval_seconds: int = Query(default=15, ge=5, le=60),
    max_events: int | None = Query(default=None, ge=1, le=100),
) -> StreamingResponse:
    """Server-Sent Events stream with heartbeats (matches Caddy flush_interval -1)."""

    async def _events() -> AsyncIterator[str]:
        sent = 0
        while max_events is None or sent < max_events:
            stmt = select(Trip).order_by(Trip.updated_at.desc()).limit(50)
            if current_user.role == UserRole.SHIPPER:
                stmt = stmt.where(Trip.shipper_id == current_user.id)
            elif current_user.role == UserRole.DRIVER:
                stmt = stmt.where(Trip.driver_id == current_user.id)
            result = await db.execute(stmt)
            trips = [
                {
                    "id": str(t.id),
                    "trip_status": t.trip_status.value,
                    "settlement_status": t.settlement_status.value,
                }
                for t in result.scalars().all()
            ]
            payload = json.dumps({"role": current_user.role.value, "trips": trips})
            yield f"event: trips\ndata: {payload}\n\n"
            sent += 1
            if max_events is not None and sent >= max_events:
                break
            await asyncio.sleep(interval_seconds)
            yield ": keep-alive\n\n"

    return StreamingResponse(
        _events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
