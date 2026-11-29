"""Candle timeframes 3m to 1d, derived from the 1-minute candles.

Each one is a TimescaleDB continuous aggregate (a view kept up to date by the database).
Real-time mode: rows not materialized yet are computed on the fly, so reads are never stale.
A derived candle is approximated if at least one of its minutes is.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMEFRAMES = {
    "3m": "3 minutes",
    "5m": "5 minutes",
    "15m": "15 minutes",
    "30m": "30 minutes",
    "1h": "1 hour",
    "4h": "4 hours",
    "1d": "1 day",
}


def upgrade() -> None:
    for name, interval in TIMEFRAMES.items():
        op.execute(f"""
            CREATE MATERIALIZED VIEW candles_{name}
            WITH (timescaledb.continuous, timescaledb.materialized_only = false) AS
            SELECT market_id,
                   time_bucket(INTERVAL '{interval}', open_time) AS open_time,
                   first(open, open_time) AS open,
                   max(high) AS high,
                   min(low) AS low,
                   last(close, open_time) AS close,
                   sum(volume) AS volume,
                   bool_or(approximated) AS approximated
            FROM candles
            GROUP BY market_id, time_bucket(INTERVAL '{interval}', open_time)
            WITH NO DATA
        """)


def downgrade() -> None:
    for name in TIMEFRAMES:
        op.execute(f"DROP MATERIALIZED VIEW candles_{name}")
