"""Move all application tables into the `app` schema so PostGIS stays separate in `public`.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-26 16:45:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_APP_TABLES = (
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
    "lane_multipliers",
    "gst_rules",
    "gst_sync_logs",
)

_APP_ENUMS = (
    "user_role",
    "truck_status",
    "load_status",
    "offer_status",
    "trip_status",
    "settlement_status",
    "payment_method",
    "payment_status",
    "cargo_category",
    "terrain_type",
    "gst_mechanism",
)


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS app")
    op.execute(
        "DO $$ BEGIN "
        "EXECUTE format('ALTER DATABASE %I SET search_path TO app, public', current_database()); "
        "END $$;"
    )
    for tbl in _APP_TABLES:
        op.execute(f"ALTER TABLE IF EXISTS public.{tbl} SET SCHEMA app")
    for typ in _APP_ENUMS:
        op.execute(
            f"DO $$ BEGIN "
            f"ALTER TYPE public.{typ} SET SCHEMA app; "
            f"EXCEPTION WHEN undefined_object THEN NULL; "
            f"END $$;"
        )


def downgrade() -> None:
    for tbl in _APP_TABLES:
        op.execute(f"ALTER TABLE IF EXISTS app.{tbl} SET SCHEMA public")
    for typ in _APP_ENUMS:
        op.execute(
            f"DO $$ BEGIN "
            f"ALTER TYPE app.{typ} SET SCHEMA public; "
            f"EXCEPTION WHEN undefined_object THEN NULL; "
            f"END $$;"
        )
    op.execute(
        "DO $$ BEGIN "
        "EXECUTE format('ALTER DATABASE %I SET search_path TO public', current_database()); "
        "END $$;"
    )
