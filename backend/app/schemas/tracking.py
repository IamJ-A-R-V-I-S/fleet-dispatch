from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GpsPingIn(BaseModel):
    client_uuid: UUID
    lat: Decimal = Field(ge=-90, le=90)
    lng: Decimal = Field(ge=-180, le=180)
    speed_kmh: Decimal | None = Field(default=None, ge=0)
    accuracy_m: Decimal | None = Field(default=None, ge=0)
    is_mocked: bool = False
    recorded_at: datetime


class GpsPingBatchIn(BaseModel):
    pings: list[GpsPingIn] = Field(min_length=1, max_length=200)


class GpsPingBatchOut(BaseModel):
    accepted: int
    duplicates: int


class GpsPingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    client_uuid: UUID
    trip_id: UUID
    driver_id: UUID
    lat: Decimal
    lng: Decimal
    speed_kmh: Decimal | None
    accuracy_m: Decimal | None
    is_mocked: bool
    recorded_at: datetime
