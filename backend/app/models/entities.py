"""Core SQLAlchemy 2.0 domain models for Fleet Dispatch.

Coordinates are stored as float/numeric degrees for portability before PostGIS
geography columns/indexes are added via a Postgres-specific migration (ADR-004).
"""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from app.core.db import Base
from app.models.enums import (
    CargoCategory,
    GstMechanism,
    LoadStatus,
    OfferStatus,
    PaymentMethod,
    PaymentStatus,
    SettlementStatus,
    TerrainType,
    TripStatus,
    TruckStatus,
    UserRole,
)
from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fcm_token: Mapped[str | None] = mapped_column(String(255))


class OtpSession(Base):
    __tablename__ = "otp_sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    phone: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class Truck(TimestampMixin, Base):
    __tablename__ = "trucks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    registration_number: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, nullable=False
    )
    vehicle_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    capacity_tons: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    assigned_driver_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[TruckStatus] = mapped_column(
        Enum(TruckStatus, name="truck_status"),
        default=TruckStatus.AVAILABLE,
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("capacity_tons > 0", name="capacity_positive"),
    )


class RateCard(TimestampMixin, Base):
    __tablename__ = "rate_cards"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    version: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    base_fare_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    per_km_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    loading_charge_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    mileage_km_per_l: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), default=Decimal("4.00"), nullable=False
    )
    diesel_price_inr: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), default=Decimal("90.00"), nullable=False
    )
    toll_per_km_inr: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), default=Decimal("2.50"), nullable=False
    )
    driver_bata_per_day_inr: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("500.00"), nullable=False
    )
    fixed_cost_per_trip_inr: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("1500.00"), nullable=False
    )
    platform_fee_inr: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint("base_fare_inr >= 0", name="base_fare_non_negative"),
        CheckConstraint("per_km_inr >= 0", name="per_km_non_negative"),
        CheckConstraint("loading_charge_inr >= 0", name="loading_charge_non_negative"),
    )


class LoadRequirement(TimestampMixin, Base):
    __tablename__ = "load_requirements"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    shipper_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    pickup_address: Mapped[str] = mapped_column(Text, nullable=False)
    pickup_lat: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    pickup_lng: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    drop_address: Mapped[str] = mapped_column(Text, nullable=False)
    drop_lat: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    drop_lng: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    distance_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    cargo_description: Mapped[str] = mapped_column(String(255), nullable=False)
    cargo_category: Mapped[CargoCategory] = mapped_column(
        Enum(CargoCategory, name="cargo_category"),
        default=CargoCategory.GENERAL,
        nullable=False,
    )
    terrain_type: Mapped[TerrainType] = mapped_column(
        Enum(TerrainType, name="terrain_type"),
        default=TerrainType.HIGHWAY,
        nullable=False,
    )
    origin_zone: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    dest_zone: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    weight_tons: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    scheduled_pickup_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[LoadStatus] = mapped_column(
        Enum(LoadStatus, name="load_status"),
        default=LoadStatus.OPEN,
        index=True,
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("distance_km > 0", name="distance_positive"),
        CheckConstraint("weight_tons > 0", name="weight_positive"),
    )


class Offer(TimestampMixin, Base):
    __tablename__ = "offers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    load_id: Mapped[UUID] = mapped_column(
        ForeignKey("load_requirements.id"), index=True, nullable=False
    )
    truck_id: Mapped[UUID] = mapped_column(ForeignKey("trucks.id"), index=True, nullable=False)
    driver_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    rate_card_id: Mapped[UUID] = mapped_column(ForeignKey("rate_cards.id"), nullable=False)
    quoted_amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    quote_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    status: Mapped[OfferStatus] = mapped_column(
        Enum(OfferStatus, name="offer_status"),
        default=OfferStatus.PENDING,
        index=True,
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("quoted_amount_inr >= 0", name="quoted_amount_non_negative"),
        Index(
            "ix_offers_one_accepted_per_load",
            "load_id",
            unique=True,
            postgresql_where=text("status = 'ACCEPTED'"),
        ),
    )


class Trip(TimestampMixin, Base):
    __tablename__ = "trips"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    load_id: Mapped[UUID] = mapped_column(
        ForeignKey("load_requirements.id"), unique=True, nullable=False
    )
    accepted_offer_id: Mapped[UUID] = mapped_column(
        ForeignKey("offers.id"), unique=True, nullable=False
    )
    shipper_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    driver_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    truck_id: Mapped[UUID] = mapped_column(ForeignKey("trucks.id"), index=True, nullable=False)
    rate_card_id: Mapped[UUID] = mapped_column(ForeignKey("rate_cards.id"), nullable=False)
    quoted_amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    quote_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    trip_status: Mapped[TripStatus] = mapped_column(
        Enum(TripStatus, name="trip_status"),
        default=TripStatus.CONFIRMED,
        index=True,
        nullable=False,
    )
    settlement_status: Mapped[SettlementStatus] = mapped_column(
        Enum(SettlementStatus, name="settlement_status"),
        default=SettlementStatus.UNPAID,
        index=True,
        nullable=False,
    )
    pod_object_key: Mapped[str | None] = mapped_column(String(255))
    invoice_object_key: Mapped[str | None] = mapped_column(String(255))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("quoted_amount_inr >= 0", name="trip_quoted_amount_non_negative"),
    )


class GpsPing(Base):
    __tablename__ = "gps_pings"

    client_uuid: Mapped[UUID] = mapped_column(primary_key=True)
    trip_id: Mapped[UUID] = mapped_column(ForeignKey("trips.id"), index=True, nullable=False)
    driver_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    lat: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    lng: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    speed_kmh: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    accuracy_m: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    is_mocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    trip_id: Mapped[UUID] = mapped_column(ForeignKey("trips.id"), index=True, nullable=False)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod, name="payment_method"), nullable=False
    )
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus, name="payment_status"),
        default=PaymentStatus.PENDING,
        index=True,
        nullable=False,
    )
    provider_ref: Mapped[str | None] = mapped_column(String(128))
    recorded_by_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    evidence_object_key: Mapped[str | None] = mapped_column(String(255))

    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="payment_amount_positive"),
    )


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    key: Mapped[str] = mapped_column(String(128), nullable=False)
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    request_path: Mapped[str] = mapped_column(String(255), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_status: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("actor_id", "key", name="actor_idempotency_key"),
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )


class LaneMultiplier(TimestampMixin, Base):
    __tablename__ = "lane_multipliers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    origin_zone: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    dest_zone: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    terrain_type: Mapped[TerrainType] = mapped_column(
        Enum(TerrainType, name="terrain_type"),
        default=TerrainType.HIGHWAY,
        nullable=False,
    )
    backhaul_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("1.00"), nullable=False
    )
    terrain_factor: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("1.00"), nullable=False
    )
    estimated_tolls_inr: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("origin_zone", "dest_zone", "terrain_type", name="lane_zone_terrain"),
        CheckConstraint("backhaul_multiplier > 0", name="backhaul_positive"),
        CheckConstraint("terrain_factor > 0", name="terrain_positive"),
    )


class GstRule(TimestampMixin, Base):
    __tablename__ = "gst_rules"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    cargo_category: Mapped[CargoCategory] = mapped_column(
        Enum(CargoCategory, name="cargo_category"), index=True, nullable=False
    )
    sac_code: Mapped[str] = mapped_column(String(16), default="996511", nullable=False)
    is_exempt: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gst_rate_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    charge_mechanism: Mapped[GstMechanism] = mapped_column(
        Enum(GstMechanism, name="gst_mechanism"), nullable=False
    )
    notification_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "cargo_category",
            "charge_mechanism",
            "effective_from",
            name="gst_category_mech_effective",
        ),
        CheckConstraint("gst_rate_percent >= 0", name="gst_rate_non_negative"),
    )


class GstSyncLog(Base):
    __tablename__ = "gst_sync_logs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )
    latest_notification: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    has_new_update: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
