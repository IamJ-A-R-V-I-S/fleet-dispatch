"""Add gst_rules, gst_sync_logs, lane_multipliers, and expanded FTL pricing columns.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-26 16:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    cargo_enum = postgresql.ENUM(
        "GENERAL",
        "AGRI_PRODUCE",
        "MILK_SALT_GRAINS",
        "ORGANIC_MANURE",
        "NEWSPAPERS",
        "RELIEF_DEFENSE",
        name="cargo_category",
    )
    terrain_enum = postgresql.ENUM(
        "HIGHWAY",
        "MIXED",
        "GHAT_HILL",
        name="terrain_type",
    )
    gst_mech_enum = postgresql.ENUM(
        "EXEMPT",
        "RCM",
        "FCM",
        name="gst_mechanism",
    )
    bind = op.get_bind()
    cargo_enum.create(bind, checkfirst=True)
    terrain_enum.create(bind, checkfirst=True)
    gst_mech_enum.create(bind, checkfirst=True)

    op.add_column(
        "rate_cards",
        sa.Column("mileage_km_per_l", sa.Numeric(6, 2), server_default="4.00", nullable=False),
    )
    op.add_column(
        "rate_cards",
        sa.Column("diesel_price_inr", sa.Numeric(8, 2), server_default="90.00", nullable=False),
    )
    op.add_column(
        "rate_cards",
        sa.Column("toll_per_km_inr", sa.Numeric(8, 2), server_default="2.50", nullable=False),
    )
    op.add_column(
        "rate_cards",
        sa.Column(
            "driver_bata_per_day_inr", sa.Numeric(10, 2), server_default="500.00", nullable=False
        ),
    )
    op.add_column(
        "rate_cards",
        sa.Column(
            "fixed_cost_per_trip_inr", sa.Numeric(12, 2), server_default="1500.00", nullable=False
        ),
    )
    op.add_column(
        "rate_cards",
        sa.Column("platform_fee_inr", sa.Numeric(10, 2), server_default="0.00", nullable=False),
    )

    op.add_column(
        "load_requirements",
        sa.Column(
            "cargo_category",
            postgresql.ENUM(
                "GENERAL",
                "AGRI_PRODUCE",
                "MILK_SALT_GRAINS",
                "ORGANIC_MANURE",
                "NEWSPAPERS",
                "RELIEF_DEFENSE",
                name="cargo_category",
                create_type=False,
            ),
            server_default="GENERAL",
            nullable=False,
        ),
    )
    op.add_column(
        "load_requirements",
        sa.Column(
            "terrain_type",
            postgresql.ENUM(
                "HIGHWAY",
                "MIXED",
                "GHAT_HILL",
                name="terrain_type",
                create_type=False,
            ),
            server_default="HIGHWAY",
            nullable=False,
        ),
    )
    op.add_column(
        "load_requirements",
        sa.Column("origin_zone", sa.String(64), server_default="", nullable=False),
    )
    op.add_column(
        "load_requirements",
        sa.Column("dest_zone", sa.String(64), server_default="", nullable=False),
    )

    op.create_table(
        "lane_multipliers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("origin_zone", sa.String(64), nullable=False),
        sa.Column("dest_zone", sa.String(64), nullable=False),
        sa.Column(
            "terrain_type",
            postgresql.ENUM(
                "HIGHWAY",
                "MIXED",
                "GHAT_HILL",
                name="terrain_type",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("backhaul_multiplier", sa.Numeric(5, 2), nullable=False),
        sa.Column("terrain_factor", sa.Numeric(5, 2), nullable=False),
        sa.Column("estimated_tolls_inr", sa.Numeric(10, 2), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("backhaul_multiplier > 0", name=op.f("ck_lane_multipliers_backhaul_positive")),
        sa.CheckConstraint("terrain_factor > 0", name=op.f("ck_lane_multipliers_terrain_positive")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lane_multipliers")),
        sa.UniqueConstraint("origin_zone", "dest_zone", "terrain_type", name="lane_zone_terrain"),
    )
    op.create_index(op.f("ix_lane_multipliers_origin_zone"), "lane_multipliers", ["origin_zone"])
    op.create_index(op.f("ix_lane_multipliers_dest_zone"), "lane_multipliers", ["dest_zone"])

    op.create_table(
        "gst_rules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "cargo_category",
            postgresql.ENUM(
                "GENERAL",
                "AGRI_PRODUCE",
                "MILK_SALT_GRAINS",
                "ORGANIC_MANURE",
                "NEWSPAPERS",
                "RELIEF_DEFENSE",
                name="cargo_category",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("sac_code", sa.String(16), nullable=False),
        sa.Column("is_exempt", sa.Boolean(), nullable=False),
        sa.Column("gst_rate_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column(
            "charge_mechanism",
            postgresql.ENUM(
                "EXEMPT",
                "RCM",
                "FCM",
                name="gst_mechanism",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("notification_ref", sa.String(128), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("gst_rate_percent >= 0", name=op.f("ck_gst_rules_gst_rate_non_negative")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gst_rules")),
        sa.UniqueConstraint(
            "cargo_category",
            "charge_mechanism",
            "effective_from",
            name="gst_category_mech_effective",
        ),
    )
    op.create_index(op.f("ix_gst_rules_cargo_category"), "gst_rules", ["cargo_category"])

    op.create_table(
        "gst_sync_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latest_notification", sa.String(255), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("has_new_update", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gst_sync_logs")),
    )
    op.create_index(op.f("ix_gst_sync_logs_checked_at"), "gst_sync_logs", ["checked_at"])

    # Seed baseline Indian GTA GST rules (SAC 996511, Notification 12/2017-CT(R)).
    op.execute(
        """
        INSERT INTO gst_rules (
            id, cargo_category, sac_code, is_exempt, gst_rate_percent,
            charge_mechanism, notification_ref, effective_from, is_active,
            created_at, updated_at
        ) VALUES
        ('10000000-0000-4000-8000-000000000001', 'GENERAL',          '996511', false,  5.00, 'RCM',    '12/2017-CT(R) GTA 5% RCM',  '2017-07-01T00:00:00Z', true, now(), now()),
        ('10000000-0000-4000-8000-000000000002', 'GENERAL',          '996511', false, 18.00, 'FCM',    '11/2017-CT(R) GTA 18% FCM', '2022-07-18T00:00:00Z', true, now(), now()),
        ('10000000-0000-4000-8000-000000000003', 'AGRI_PRODUCE',     '996511', true,   0.00, 'EXEMPT', '12/2017-CT(R) Sl.21(a)',    '2017-07-01T00:00:00Z', true, now(), now()),
        ('10000000-0000-4000-8000-000000000004', 'MILK_SALT_GRAINS', '996511', true,   0.00, 'EXEMPT', '12/2017-CT(R) Sl.21(e/f)',  '2017-07-01T00:00:00Z', true, now(), now()),
        ('10000000-0000-4000-8000-000000000005', 'ORGANIC_MANURE',   '996511', true,   0.00, 'EXEMPT', '12/2017-CT(R) Sl.21(g)',    '2017-07-01T00:00:00Z', true, now(), now()),
        ('10000000-0000-4000-8000-000000000006', 'NEWSPAPERS',       '996511', true,   0.00, 'EXEMPT', '12/2017-CT(R) Sl.21(c)',    '2017-07-01T00:00:00Z', true, now(), now()),
        ('10000000-0000-4000-8000-000000000007', 'RELIEF_DEFENSE',   '996511', true,   0.00, 'EXEMPT', '12/2017-CT(R) Sl.21(a/b)',  '2017-07-01T00:00:00Z', true, now(), now())
        """
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_gst_sync_logs_checked_at"), table_name="gst_sync_logs")
    op.drop_table("gst_sync_logs")
    op.drop_index(op.f("ix_gst_rules_cargo_category"), table_name="gst_rules")
    op.drop_table("gst_rules")
    op.drop_index(op.f("ix_lane_multipliers_dest_zone"), table_name="lane_multipliers")
    op.drop_index(op.f("ix_lane_multipliers_origin_zone"), table_name="lane_multipliers")
    op.drop_table("lane_multipliers")
    op.drop_column("load_requirements", "dest_zone")
    op.drop_column("load_requirements", "origin_zone")
    op.drop_column("load_requirements", "terrain_type")
    op.drop_column("load_requirements", "cargo_category")
    op.drop_column("rate_cards", "platform_fee_inr")
    op.drop_column("rate_cards", "fixed_cost_per_trip_inr")
    op.drop_column("rate_cards", "driver_bata_per_day_inr")
    op.drop_column("rate_cards", "toll_per_km_inr")
    op.drop_column("rate_cards", "diesel_price_inr")
    op.drop_column("rate_cards", "mileage_km_per_l")
    bind = op.get_bind()
    postgresql.ENUM(name="gst_mechanism").drop(bind, checkfirst=True)
    postgresql.ENUM(name="terrain_type").drop(bind, checkfirst=True)
    postgresql.ENUM(name="cargo_category").drop(bind, checkfirst=True)
