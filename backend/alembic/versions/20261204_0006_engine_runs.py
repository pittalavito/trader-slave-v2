"""Engine runs: cost profiles, runs, their strategies and markets, orders, positions, events, equity snapshots.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(name: str, *values: str) -> postgresql.ENUM:
    return postgresql.ENUM(*values, name=name, create_type=False)


market_type = _enum("market_type", "spot", "perpetual")  # created by 0002
run_kind = _enum("run_kind", "backtest", "simulation", "live")
run_status = _enum("run_status", "queued", "running", "finished", "failed", "stopped")
run_strategy_status = _enum("run_strategy_status", "active", "paused", "stopped")
timeframe = _enum("timeframe", "1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d")
order_purpose = _enum("order_purpose", "entry", "exit", "stop")
order_side = _enum("order_side", "buy", "sell")
order_type = _enum("order_type", "market", "limit", "stop")
order_on_expiry = _enum("order_on_expiry", "cancel", "market")
order_status = _enum("order_status", "pending", "partially_filled", "filled", "cancelled", "expired", "rejected")
position_side = _enum("position_side", "long", "short")
position_status = _enum("position_status", "open", "closed", "liquidated")
position_close_reason = _enum("position_close_reason", "signal", "stop", "liquidation", "emergency", "end_of_run")
engine_event_kind = _enum(
    "engine_event_kind",
    "signal",
    "entry_blocked",
    "order_sent",
    "order_filled",
    "order_expired",
    "order_to_market",
    "stop_hit",
    "position_closed",
    "liquidation",
    "brake_triggered",
    "error",
)
NEW_ENUMS = (
    run_kind,
    run_status,
    run_strategy_status,
    timeframe,
    order_purpose,
    order_side,
    order_type,
    order_on_expiry,
    order_status,
    position_side,
    position_status,
    position_close_reason,
    engine_event_kind,
)
MAX_NAME_LENGTH = 63  # Postgres limit for names of constraints and indexes
TABLES = (
    "engine_equity_snapshots",
    "engine_events",
    "engine_orders",
    "engine_positions",
    "engine_run_strategy_markets",
    "engine_run_strategies",
    "engine_runs",
    "cost_profiles",
)


def _money(name: str, *, nullable: bool = False, zero: bool = False) -> sa.Column:
    return sa.Column(name, sa.Numeric(), nullable=nullable, server_default="0" if zero else None)


def _time(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _created_at() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def _fk(table: str, column: str, target: str, ondelete: str | None = "CASCADE") -> sa.Column:
    name = f"fk_{table}_{column}_{target.split('.')[0]}"
    if len(name) > MAX_NAME_LENGTH:
        name = f"fk_{table}_{column}"
    foreign_key = sa.ForeignKey(target, name=name, ondelete=ondelete)
    return sa.Column(column, sa.Integer(), foreign_key, nullable=False)


def _optional_fk(table: str, column: str, target: str, ondelete: str | None = "CASCADE") -> sa.Column:
    foreign_key_column = _fk(table, column, target, ondelete)
    foreign_key_column.nullable = True
    return foreign_key_column


def _create_cost_profiles() -> None:
    op.create_table(
        "cost_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("market_type", market_type, nullable=False),
        _money("maker_fee"),
        _money("taker_fee"),
        _money("default_slippage"),
        sa.Column("slippages", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("note", sa.String(2000), nullable=True),
        _created_at(),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_cost_profiles"),
        sa.UniqueConstraint("name", name="uq_cost_profiles_name"),
    )


def _create_runs() -> None:
    op.create_table(
        "engine_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", run_kind, nullable=False),
        sa.Column("status", run_status, server_default="queued", nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=True),
        _optional_fk("engine_runs", "job_id", "jobs.id", "SET NULL"),
        _optional_fk("engine_runs", "created_by", "users.id", "SET NULL"),
        sa.Column("name", sa.String(200), nullable=False),
        _money("starting_capital"),
        sa.Column("currency", sa.String(10), nullable=False),
        _time("period_start", nullable=True),
        _time("period_end", nullable=True),
        _time("started_at", nullable=True),
        _time("ended_at", nullable=True),
        sa.Column("code_version", sa.String(64), nullable=False),
        sa.Column("settings", postgresql.JSONB(), nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_engine_runs"),
    )


def _create_run_strategies() -> None:
    op.create_table(
        "engine_run_strategies",
        sa.Column("id", sa.Integer(), primary_key=True),
        _fk("engine_run_strategies", "run_id", "engine_runs.id"),
        sa.Column("strategy", sa.String(100), nullable=False),
        sa.Column("timeframe", timeframe, nullable=False),
        _money("capital_share"),
        sa.Column("params", postgresql.JSONB(), server_default="{}", nullable=False),
        _money("risk_per_trade"),
        _money("max_position"),
        _money("max_leverage"),
        _money("daily_loss_limit", nullable=True),
        sa.Column("max_open_positions", sa.Integer(), nullable=True),
        sa.Column("costs", postgresql.JSONB(), nullable=False),
        sa.Column("status", run_strategy_status, server_default="active", nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_engine_run_strategies"),
    )
    op.create_index("ix_engine_run_strategies_run_id", "engine_run_strategies", ["run_id"])
    op.create_table(
        "engine_run_strategy_markets",
        _fk("engine_run_strategy_markets", "run_strategy_id", "engine_run_strategies.id"),
        _fk("engine_run_strategy_markets", "market_id", "markets.id", None),
        sa.PrimaryKeyConstraint("run_strategy_id", "market_id", name="pk_engine_run_strategy_markets"),
    )


def _create_positions() -> None:
    op.create_table(
        "engine_positions",
        sa.Column("id", sa.Integer(), primary_key=True),
        _fk("engine_positions", "run_id", "engine_runs.id"),
        _fk("engine_positions", "run_strategy_id", "engine_run_strategies.id"),
        _fk("engine_positions", "market_id", "markets.id", None),
        sa.Column("side", position_side, nullable=False),
        sa.Column("status", position_status, server_default="open", nullable=False),
        _money("quantity"),
        _money("entry_price"),
        _money("exit_price", nullable=True),
        sa.Column("leverage", sa.Numeric(), server_default="1", nullable=False),
        _money("margin"),
        _money("liquidation_price", nullable=True),
        _money("stop_price"),
        sa.Column("entry_reason", sa.String(500), nullable=False),
        sa.Column("close_reason", position_close_reason, nullable=True),
        _time("opened_at"),
        _time("closed_at", nullable=True),
        _money("fees", zero=True),
        _money("funding", zero=True),
        _money("slippage", zero=True),
        _money("net_pnl", nullable=True),
        _money("max_unrealized_gain", zero=True),
        _money("max_unrealized_loss", zero=True),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_engine_positions"),
    )
    op.create_index("ix_engine_positions_run_id", "engine_positions", ["run_id"])
    op.create_index("ix_engine_positions_run_strategy_id", "engine_positions", ["run_strategy_id"])


def _create_orders() -> None:
    op.create_table(
        "engine_orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        _fk("engine_orders", "run_id", "engine_runs.id"),
        _fk("engine_orders", "run_strategy_id", "engine_run_strategies.id"),
        _fk("engine_orders", "market_id", "markets.id", None),
        _optional_fk("engine_orders", "position_id", "engine_positions.id"),
        sa.Column("purpose", order_purpose, nullable=False),
        sa.Column("side", order_side, nullable=False),
        sa.Column("order_type", order_type, nullable=False),
        _money("quantity"),
        _money("limit_price", nullable=True),
        _money("stop_price", nullable=True),
        _time("valid_until", nullable=True),
        sa.Column("on_expiry", order_on_expiry, nullable=True),
        sa.Column("status", order_status, server_default="pending", nullable=False),
        _money("filled_quantity", zero=True),
        _money("average_price", nullable=True),
        _money("fee", zero=True),
        _money("slippage", zero=True),
        sa.Column("exchange_order_id", sa.String(100), nullable=True),
        _time("placed_at"),
        _time("finished_at", nullable=True),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_engine_orders"),
    )
    for column in ("run_id", "run_strategy_id", "position_id"):
        op.create_index(f"ix_engine_orders_{column}", "engine_orders", [column])


def _create_events_and_equity() -> None:
    op.create_table(
        "engine_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        _fk("engine_events", "run_id", "engine_runs.id"),
        _optional_fk("engine_events", "run_strategy_id", "engine_run_strategies.id"),
        _optional_fk("engine_events", "market_id", "markets.id", None),
        _optional_fk("engine_events", "position_id", "engine_positions.id"),
        _optional_fk("engine_events", "order_id", "engine_orders.id"),
        _time("time"),
        sa.Column("kind", engine_event_kind, nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("details", postgresql.JSONB(), server_default="{}", nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_engine_events"),
    )
    op.create_index("ix_engine_events_run_id_time", "engine_events", ["run_id", "time"])
    op.create_table(
        "engine_equity_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        _fk("engine_equity_snapshots", "run_id", "engine_runs.id"),
        _optional_fk("engine_equity_snapshots", "run_strategy_id", "engine_run_strategies.id"),
        _time("time"),
        _money("equity"),
        _money("cash"),
        _money("unrealized_pnl"),
        sa.Column("open_positions", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_engine_equity_snapshots"),
    )
    op.create_index("ix_engine_equity_snapshots_run_strategy_time", "engine_equity_snapshots", ["run_id", "run_strategy_id", "time"])


def upgrade() -> None:
    for enum in NEW_ENUMS:
        enum.create(op.get_bind(), checkfirst=True)
    _create_cost_profiles()
    _create_runs()
    _create_run_strategies()
    _create_positions()
    _create_orders()
    _create_events_and_equity()


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)
    for enum in reversed(NEW_ENUMS):
        enum.drop(op.get_bind(), checkfirst=True)
