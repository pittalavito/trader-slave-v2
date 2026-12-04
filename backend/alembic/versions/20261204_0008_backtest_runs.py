"""Backtest: run tables aligned with the risk and sizing choices (engine part 4) and ready for the backtest.

- engine_run_strategies: one fixed leverage per strategy (max_leverage -> leverage); the position cap and the
  open positions limit leave the strategy (capital x leverage, and the portfolio limit in the run settings);
- cost_profiles: quantity step and minimum by coin (quantity_rules);
- engine_runs: the reason when a run fails or is stopped (error) and what the report must say about the data
  (data_notes: missing minutes by market, when each strategy finished its warm-up).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("engine_run_strategies", "max_leverage", new_column_name="leverage")
    op.drop_column("engine_run_strategies", "max_position")
    op.drop_column("engine_run_strategies", "max_open_positions")
    op.add_column("cost_profiles", sa.Column("quantity_rules", JSONB(), nullable=False, server_default="{}"))
    op.add_column("engine_runs", sa.Column("error", sa.String(1000), nullable=True))
    op.add_column("engine_runs", sa.Column("data_notes", JSONB(), nullable=False, server_default="{}"))


def downgrade() -> None:
    op.drop_column("engine_runs", "data_notes")
    op.drop_column("engine_runs", "error")
    op.drop_column("cost_profiles", "quantity_rules")
    op.add_column("engine_run_strategies", sa.Column("max_open_positions", sa.Integer(), nullable=True))
    op.add_column("engine_run_strategies", sa.Column("max_position", sa.Numeric(), nullable=False, server_default="1"))
    op.alter_column("engine_run_strategies", "leverage", new_column_name="max_leverage")
