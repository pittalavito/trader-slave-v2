"""Market data: markets, candles, funding rates, data anomalies, market caps.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

market_type = postgresql.ENUM("spot", "perpetual", name="market_type", create_type=False)
anomaly_kind = postgresql.ENUM("gap", "suspicious", "corrected", name="anomaly_kind", create_type=False)
anomaly_status = postgresql.ENUM("to_review", "filled", "kept", name="anomaly_status", create_type=False)


def upgrade() -> None:
    for enum in (market_type, anomaly_kind, anomaly_status):
        enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "markets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("market_type", market_type, nullable=False),
        sa.Column("symbol", sa.String(50), nullable=False),
        sa.Column("base_asset", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_markets"),
        sa.UniqueConstraint("source", "market_type", "symbol", name="uq_markets_source_type_symbol"),
    )
    op.create_index("ix_markets_base_asset", "markets", ["base_asset"])

    op.create_table(
        "candles",
        sa.Column("market_id", sa.Integer(), sa.ForeignKey("markets.id", name="fk_candles_market_id_markets"), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Numeric(), nullable=False),
        sa.Column("high", sa.Numeric(), nullable=False),
        sa.Column("low", sa.Numeric(), nullable=False),
        sa.Column("close", sa.Numeric(), nullable=False),
        sa.Column("volume", sa.Numeric(), nullable=False),
        sa.Column("approximated", sa.Boolean(), server_default="false", nullable=False),
        sa.PrimaryKeyConstraint("market_id", "open_time", name="pk_candles"),
    )
    # Hypertable: TimescaleDB splits the candles in chunks by time, fast on millions of rows.
    # No extra time index: the primary key (market_id, open_time) already serves our reads.
    op.execute("SELECT create_hypertable('candles', by_range('open_time'), create_default_indexes => false)")

    op.create_table(
        "funding_rates",
        sa.Column("market_id", sa.Integer(), sa.ForeignKey("markets.id", name="fk_funding_rates_market_id_markets"), nullable=False),
        sa.Column("funding_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rate", sa.Numeric(), nullable=False),
        sa.PrimaryKeyConstraint("market_id", "funding_time", name="pk_funding_rates"),
    )

    op.create_table(
        "data_anomalies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("market_id", sa.Integer(), sa.ForeignKey("markets.id", name="fk_data_anomalies_market_id_markets"), nullable=False),
        sa.Column("kind", anomaly_kind, nullable=False),
        sa.Column("status", anomaly_status, server_default="to_review", nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("note", sa.String(2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_data_anomalies"),
    )
    op.create_index("ix_data_anomalies_market_id", "data_anomalies", ["market_id"])

    op.create_table(
        "market_caps",
        sa.Column("base_asset", sa.String(20), nullable=False),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("market_cap", sa.Numeric(), nullable=False),
        sa.PrimaryKeyConstraint("base_asset", "source", "time", name="pk_market_caps"),
    )


def downgrade() -> None:
    op.drop_table("market_caps")
    op.drop_index("ix_data_anomalies_market_id", table_name="data_anomalies")
    op.drop_table("data_anomalies")
    op.drop_table("funding_rates")
    op.drop_table("candles")
    op.drop_index("ix_markets_base_asset", table_name="markets")
    op.drop_table("markets")
    for enum in (anomaly_status, anomaly_kind, market_type):
        enum.drop(op.get_bind(), checkfirst=True)
