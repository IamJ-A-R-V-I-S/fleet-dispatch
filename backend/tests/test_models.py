from app import models  # noqa: F401
from app.core.db import Base


def test_expected_tables_registered() -> None:
    expected = {
        "users",
        "otp_sessions",
        "trucks",
        "rate_cards",
        "load_requirements",
        "offers",
        "trips",
        "gps_pings",
        "payments",
        "idempotency_keys",
        "audit_events",
    }
    assert expected.issubset(Base.metadata.tables.keys())


def test_trip_and_settlement_statuses_are_separate() -> None:
    trip_cols = Base.metadata.tables["trips"].c
    assert "trip_status" in trip_cols
    assert "settlement_status" in trip_cols


def test_offer_has_single_accepted_partial_unique_index() -> None:
    indexes = {idx.name: idx for idx in Base.metadata.tables["offers"].indexes}
    idx = indexes["ix_offers_one_accepted_per_load"]
    assert idx.unique is True
    assert "status = 'ACCEPTED'" in str(idx.dialect_options["postgresql"]["where"])


def test_gps_ping_deduplicates_by_client_uuid() -> None:
    pk_cols = [col.name for col in Base.metadata.tables["gps_pings"].primary_key.columns]
    assert pk_cols == ["client_uuid"]
