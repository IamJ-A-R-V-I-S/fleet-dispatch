"""ARQ worker entry point. Business truth stays in Postgres; jobs are idempotent."""

from datetime import UTC, datetime
from typing import ClassVar

from app.core.audit import record_audit_event
from app.core.config import settings
from app.core.db import get_session_factory
from app.models.entities import LoadRequirement, Offer
from app.models.enums import LoadStatus, OfferStatus
from arq import cron
from arq.connections import RedisSettings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def expire_stale_offers_in_session(
    db: AsyncSession,
    *,
    now: datetime | None = None,
) -> dict[str, int]:
    current = datetime.now(UTC) if now is None else now
    result = await db.execute(
        select(Offer).where(
            Offer.status == OfferStatus.PENDING,
            Offer.expires_at <= current,
        )
    )
    stale_offers = list(result.scalars().all())
    if not stale_offers:
        return {"expired_offers": 0, "reopened_loads": 0}

    affected_load_ids = set()
    for offer in stale_offers:
        offer.status = OfferStatus.EXPIRED
        affected_load_ids.add(offer.load_id)
        record_audit_event(
            db,
            actor_id=None,
            entity_type="offer",
            entity_id=offer.id,
            action="offer.expired",
            payload={"load_id": str(offer.load_id)},
        )

    await db.flush()

    reopened = 0
    for load_id in affected_load_ids:
        remaining = await db.execute(
            select(Offer.id)
            .where(
                Offer.load_id == load_id,
                Offer.status.in_([OfferStatus.PENDING, OfferStatus.ACCEPTED]),
            )
            .limit(1)
        )
        if remaining.scalar_one_or_none() is not None:
            continue
        load = await db.get(LoadRequirement, load_id)
        if load is not None and load.status == LoadStatus.OFFERED:
            load.status = LoadStatus.OPEN
            reopened += 1
            record_audit_event(
                db,
                actor_id=None,
                entity_type="load",
                entity_id=load.id,
                action="load.reopened_after_offer_expiry",
            )

    await db.commit()
    return {"expired_offers": len(stale_offers), "reopened_loads": reopened}


async def expire_pending_offers(ctx: dict) -> dict[str, int]:
    """Scheduled job: expire overdue offers and reopen loads with no active offers."""
    async with get_session_factory()() as db:
        return await expire_stale_offers_in_session(db)


async def scaffold_job(ctx: dict) -> str:
    """Placeholder job proving the worker entry point; safe to remove later."""
    return "worker-ready"


class WorkerSettings:
    functions: ClassVar[list] = [scaffold_job, expire_pending_offers]
    cron_jobs: ClassVar[list] = [cron(expire_pending_offers, second=0)]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
