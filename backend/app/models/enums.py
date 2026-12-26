"""Domain enums. Trip status and settlement status remain strictly separate (ADR-011)."""

from enum import StrEnum


class UserRole(StrEnum):
    SHIPPER = "shipper"
    DRIVER = "driver"
    ADMIN = "admin"


class TruckStatus(StrEnum):
    AVAILABLE = "available"
    ON_TRIP = "on_trip"
    MAINTENANCE = "maintenance"
    INACTIVE = "inactive"


class LoadStatus(StrEnum):
    OPEN = "open"
    OFFERED = "offered"
    BOOKED = "booked"
    CANCELLED = "cancelled"


class OfferStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class TripStatus(StrEnum):
    CONFIRMED = "confirmed"
    PICKUP_ARRIVED = "pickup_arrived"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class SettlementStatus(StrEnum):
    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"
    DISPUTED = "disputed"


class PaymentMethod(StrEnum):
    UPI = "upi"
    BANK_TRANSFER = "bank_transfer"
    CASH = "cash"
    ONLINE_LINK = "online_link"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    DISPUTED = "disputed"


class CargoCategory(StrEnum):
    GENERAL = "general"
    AGRI_PRODUCE = "agri_produce"
    MILK_SALT_GRAINS = "milk_salt_grains"
    ORGANIC_MANURE = "organic_manure"
    NEWSPAPERS = "newspapers"
    RELIEF_DEFENSE = "relief_defense"


class TerrainType(StrEnum):
    HIGHWAY = "highway"
    MIXED = "mixed"
    GHAT_HILL = "ghat_hill"


class GstMechanism(StrEnum):
    EXEMPT = "exempt"
    RCM = "rcm"
    FCM = "fcm"
