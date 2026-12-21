"""Server-side quote calculator. Never trust client-supplied prices."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.models.entities import RateCard

_TWO_PLACES = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_quote(rate_card: RateCard, distance_km: Decimal) -> tuple[Decimal, dict[str, Any]]:
    base_fare = _money(Decimal(rate_card.base_fare_inr))
    per_km = _money(Decimal(rate_card.per_km_inr))
    distance = Decimal(distance_km)
    distance_charge = _money(distance * per_km)
    loading_charge = _money(Decimal(rate_card.loading_charge_inr))
    total = _money(base_fare + distance_charge + loading_charge)
    breakdown: dict[str, Any] = {
        "rate_card_version": rate_card.version,
        "vehicle_type": rate_card.vehicle_type,
        "distance_km": str(distance),
        "base_fare_inr": str(base_fare),
        "per_km_inr": str(per_km),
        "distance_charge_inr": str(distance_charge),
        "loading_charge_inr": str(loading_charge),
        "total_inr": str(total),
        "currency": "INR",
    }
    return total, breakdown
