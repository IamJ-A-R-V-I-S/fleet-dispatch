from app import models  # noqa: F401
from app.core.db import Base


def test_expected_tables_registered() -> None:
    expected = {
        "app.users",
        "app.otp_sessions",
        "app.trucks",
        "app.rate_cards",
        "app.load_requirements",
        "app.offers",
        "app.trips",
        "app.gps_pings",
        "app.payments",
        "app.idempotency_keys",
        "app.audit_events",
        "app.lane_multipliers",
        "app.gst_rules",
        "app.gst_sync_logs",
    }
    assert expected.issubset(Base.metadata.tables.keys())


def test_trip_and_settlement_statuses_are_separate() -> None:
    trip_cols = Base.metadata.tables["app.trips"].c
    assert "trip_status" in trip_cols
    assert "settlement_status" in trip_cols


def test_offer_has_single_accepted_partial_unique_index() -> None:
    indexes = {idx.name: idx for idx in Base.metadata.tables["app.offers"].indexes}
    idx = indexes["ix_offers_one_accepted_per_load"]
    assert idx.unique is True
    assert "status = 'ACCEPTED'" in str(idx.dialect_options["postgresql"]["where"])


def test_gps_ping_deduplicates_by_client_uuid() -> None:
    pk_cols = [col.name for col in Base.metadata.tables["app.gps_pings"].primary_key.columns]
    assert pk_cols == ["client_uuid"]
