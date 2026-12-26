"""Server-side FTL freight quote calculator reading DB rate cards, lanes, and GST rules."""

import math
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.models.entities import GstRule, LaneMultiplier, RateCard
from app.models.enums import GstMechanism, TerrainType

_TWO_PLACES = Decimal("0.01")
_HUNDRED = Decimal(100)
_DEFAULT_TERRAIN_FACTORS: dict[TerrainType, Decimal] = {
    TerrainType.HIGHWAY: Decimal("1.00"),
    TerrainType.MIXED: Decimal("1.10"),
    TerrainType.GHAT_HILL: Decimal("1.25"),
}


def _money(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def calculate_quote(
    rate_card: RateCard,
    distance_km: Decimal,
    *,
    lane: LaneMultiplier | None = None,
    gst_rule: GstRule | None = None,
    terrain_type: TerrainType = TerrainType.HIGHWAY,
) -> tuple[Decimal, dict[str, Any]]:
    distance = Decimal(distance_km)

    # Use full FTL cost stack when mileage/diesel are configured; fallback safely otherwise.
    mileage = Decimal(rate_card.mileage_km_per_l or Decimal("4.00"))
    diesel = Decimal(rate_card.diesel_price_inr or Decimal("90.00"))
    toll_per_km = Decimal(rate_card.toll_per_km_inr or Decimal("0.00"))
    bata_per_day = Decimal(rate_card.driver_bata_per_day_inr or Decimal("0.00"))
    fixed_cost = Decimal(rate_card.fixed_cost_per_trip_inr or Decimal("0.00"))
    loading_charge = _money(Decimal(rate_card.loading_charge_inr or Decimal("0.00")))
    platform_fee = _money(Decimal(rate_card.platform_fee_inr or Decimal("0.00")))

    fuel_cost = _money((distance / mileage) * diesel)
    tolls_cost = (
        _money(Decimal(lane.estimated_tolls_inr))
        if lane is not None and lane.estimated_tolls_inr is not None
        else _money(distance * toll_per_km)
    )
    transit_days = max(1, math.ceil(float(distance) / 400.0))
    driver_bata = _money(Decimal(transit_days) * bata_per_day)
    core_cost = _money(fuel_cost + tolls_cost + driver_bata + fixed_cost)

    backhaul_mult = Decimal(lane.backhaul_multiplier) if lane is not None else Decimal("1.00")
    terrain_factor = (
        Decimal(lane.terrain_factor)
        if lane is not None
        else _DEFAULT_TERRAIN_FACTORS.get(terrain_type, Decimal("1.00"))
    )

    adjusted_freight = _money(core_cost * backhaul_mult * terrain_factor)
    pre_tax_total = _money(adjusted_freight + loading_charge + platform_fee)

    gst_rate = Decimal("0.00")
    mechanism = GstMechanism.EXEMPT
    notification_ref = "none"
    sac_code = "996511"
    gst_amount = Decimal("0.00")
    rcm_shipper_tax = Decimal("0.00")

    if gst_rule is not None:
        gst_rate = Decimal(gst_rule.gst_rate_percent)
        mechanism = gst_rule.charge_mechanism
        notification_ref = gst_rule.notification_ref
        sac_code = gst_rule.sac_code
        if not gst_rule.is_exempt and mechanism == GstMechanism.FCM:
            gst_amount = _money(pre_tax_total * (gst_rate / _HUNDRED))
        elif not gst_rule.is_exempt and mechanism == GstMechanism.RCM:
            rcm_shipper_tax = _money(pre_tax_total * (gst_rate / _HUNDRED))

    total = _money(pre_tax_total + gst_amount)
    breakdown: dict[str, Any] = {
        "rate_card_version": rate_card.version,
        "vehicle_type": rate_card.vehicle_type,
        "distance_km": str(distance),
        "fuel_cost_inr": str(fuel_cost),
        "tolls_cost_inr": str(tolls_cost),
        "transit_days": transit_days,
        "driver_bata_inr": str(driver_bata),
        "fixed_cost_inr": str(fixed_cost),
        "core_cost_inr": str(core_cost),
        "backhaul_multiplier": str(backhaul_mult),
        "terrain_factor": str(terrain_factor),
        "adjusted_freight_inr": str(adjusted_freight),
        "loading_charge_inr": str(loading_charge),
        "platform_fee_inr": str(platform_fee),
        "pre_tax_total_inr": str(pre_tax_total),
        "sac_code": sac_code,
        "gst_mechanism": mechanism.value,
        "gst_rate_percent": str(gst_rate),
        "gst_amount_inr": str(gst_amount),
        "rcm_shipper_tax_inr": str(rcm_shipper_tax),
        "gst_notification_ref": notification_ref,
        "total_inr": str(total),
        "currency": "INR",
    }
    return total, breakdown
