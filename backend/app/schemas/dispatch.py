from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.models.enums import (
    CargoCategory,
    GstMechanism,
    LoadStatus,
    OfferStatus,
    SettlementStatus,
    TerrainType,
    TripStatus,
    TruckStatus,
)
from pydantic import BaseModel, ConfigDict, Field


class TruckCreateIn(BaseModel):
    registration_number: str = Field(min_length=4, max_length=32)
    vehicle_type: str = Field(min_length=2, max_length=48)
    capacity_tons: Decimal = Field(gt=0)
    owner_id: UUID | None = None
    assigned_driver_id: UUID | None = None


class TruckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    registration_number: str
    vehicle_type: str
    capacity_tons: Decimal
    owner_id: UUID
    assigned_driver_id: UUID | None
    status: TruckStatus


class RateCardCreateIn(BaseModel):
    version: str = Field(min_length=1, max_length=32)
    vehicle_type: str = Field(min_length=2, max_length=48)
    base_fare_inr: Decimal = Field(ge=0)
    per_km_inr: Decimal = Field(ge=0)
    loading_charge_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    mileage_km_per_l: Decimal = Field(default=Decimal("4.00"), gt=0)
    diesel_price_inr: Decimal = Field(default=Decimal("90.00"), ge=0)
    toll_per_km_inr: Decimal = Field(default=Decimal("2.50"), ge=0)
    driver_bata_per_day_inr: Decimal = Field(default=Decimal("500.00"), ge=0)
    fixed_cost_per_trip_inr: Decimal = Field(default=Decimal("1500.00"), ge=0)
    platform_fee_inr: Decimal = Field(default=Decimal("0.00"), ge=0)
    effective_from: datetime


class RateCardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: str
    vehicle_type: str
    base_fare_inr: Decimal
    per_km_inr: Decimal
    loading_charge_inr: Decimal
    mileage_km_per_l: Decimal
    diesel_price_inr: Decimal
    toll_per_km_inr: Decimal
    driver_bata_per_day_inr: Decimal
    fixed_cost_per_trip_inr: Decimal
    platform_fee_inr: Decimal
    effective_from: datetime
    is_active: bool


class GstRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cargo_category: CargoCategory
    sac_code: str
    is_exempt: bool
    gst_rate_percent: Decimal
    charge_mechanism: GstMechanism
    notification_ref: str
    effective_from: datetime
    is_active: bool


class LoadCreateIn(BaseModel):
    pickup_address: str = Field(min_length=3, max_length=500)
    pickup_lat: Decimal = Field(ge=-90, le=90)
    pickup_lng: Decimal = Field(ge=-180, le=180)
    drop_address: str = Field(min_length=3, max_length=500)
    drop_lat: Decimal = Field(ge=-90, le=90)
    drop_lng: Decimal = Field(ge=-180, le=180)
    distance_km: Decimal = Field(gt=0)
    vehicle_type: str = Field(min_length=2, max_length=48)
    cargo_description: str = Field(min_length=2, max_length=255)
    cargo_category: CargoCategory = CargoCategory.GENERAL
    terrain_type: TerrainType = TerrainType.HIGHWAY
    origin_zone: str = Field(default="", max_length=64)
    dest_zone: str = Field(default="", max_length=64)
    weight_tons: Decimal = Field(gt=0)
    scheduled_pickup_at: datetime


class LoadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shipper_id: UUID
    pickup_address: str
    pickup_lat: Decimal
    pickup_lng: Decimal
    drop_address: str
    drop_lat: Decimal
    drop_lng: Decimal
    distance_km: Decimal
    vehicle_type: str
    cargo_description: str
    cargo_category: CargoCategory = CargoCategory.GENERAL
    terrain_type: TerrainType = TerrainType.HIGHWAY
    origin_zone: str = ""
    dest_zone: str = ""
    weight_tons: Decimal
    scheduled_pickup_at: datetime
    status: LoadStatus


class OfferCreateIn(BaseModel):
    load_id: UUID
    truck_id: UUID
    driver_id: UUID
    ttl_seconds: int = Field(default=300, ge=30, le=86400)
    gst_mechanism: GstMechanism | None = None


class OfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    load_id: UUID
    truck_id: UUID
    driver_id: UUID
    rate_card_id: UUID
    quoted_amount_inr: Decimal
    quote_breakdown: dict[str, Any]
    expires_at: datetime
    status: OfferStatus


class TripStatusUpdateIn(BaseModel):
    trip_status: TripStatus


class SettlementStatusUpdateIn(BaseModel):
    settlement_status: SettlementStatus


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    load_id: UUID
    accepted_offer_id: UUID
    shipper_id: UUID
    driver_id: UUID
    truck_id: UUID
    rate_card_id: UUID
    quoted_amount_inr: Decimal
    quote_breakdown: dict[str, Any]
    trip_status: TripStatus
    settlement_status: SettlementStatus
    pod_object_key: str | None = None
    invoice_object_key: str | None = None
    started_at: datetime | None = None
    delivered_at: datetime | None = None
    cancelled_at: datetime | None = None
