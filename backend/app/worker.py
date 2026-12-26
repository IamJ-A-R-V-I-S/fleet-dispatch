"""ARQ worker entry point. Business truth stays in Postgres; jobs are idempotent."""

import asyncio
import hashlib
import urllib.request
from datetime import UTC, datetime
from typing import ClassVar

from app.core.audit import record_audit_event
from app.core.config import settings
from app.core.db import get_session_factory
from app.models.entities import GstSyncLog, LoadRequirement, Offer
from app.models.enums import LoadStatus, OfferStatus
from arq import cron
from arq.connections import RedisSettings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

CBIC_NOTIFICATIONS_URL = "https://taxinformation.cbic.gov.in/"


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


def _fetch_cbic_hash(url: str = CBIC_NOTIFICATIONS_URL) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "fleet-dispatch-gst-watcher/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read()
    return hashlib.sha256(body).hexdigest()


async def check_cbic_gst_in_session(
    db: AsyncSession,
    *,
    content_hash: str,
    source_url: str = CBIC_NOTIFICATIONS_URL,
    latest_notification: str = "",
) -> dict[str, bool | str]:
    prev_result = await db.execute(
        select(GstSyncLog.content_hash)
        .where(GstSyncLog.source_url == source_url)
        .order_by(GstSyncLog.checked_at.desc())
        .limit(1)
    )
    prev_hash = prev_result.scalar_one_or_none()
    has_new = prev_hash is not None and prev_hash != content_hash

    log_entry = GstSyncLog(
        source_url=source_url,
        latest_notification=latest_notification,
        content_hash=content_hash,
        has_new_update=has_new,
    )
    db.add(log_entry)
    await db.flush()
    if has_new:
        record_audit_event(
            db,
            actor_id=None,
            entity_type="gst_sync_log",
            entity_id=log_entry.id,
            action="gst.cbic_update_detected",
            payload={"source_url": source_url, "content_hash": content_hash},
        )
    await db.commit()
    return {"has_new_update": has_new, "content_hash": content_hash}


async def check_cbic_gst_updates(ctx: dict) -> dict[str, bool | str]:
    """Daily watcher: records CBIC page hash in gst_sync_logs for admin review."""
    content_hash = await asyncio.to_thread(_fetch_cbic_hash)
    async with get_session_factory()() as db:
        return await check_cbic_gst_in_session(db, content_hash=content_hash)


async def scaffold_job(ctx: dict) -> str:
    """Placeholder job proving the worker entry point; safe to remove later."""
    return "worker-ready"


class WorkerSettings:
    functions: ClassVar[list] = [scaffold_job, expire_pending_offers, check_cbic_gst_updates]
    cron_jobs: ClassVar[list] = [
        cron(expire_pending_offers, second=0),
        cron(check_cbic_gst_updates, hour=3, minute=0, second=0),
    ]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
