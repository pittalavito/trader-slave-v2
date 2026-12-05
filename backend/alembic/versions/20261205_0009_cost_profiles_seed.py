"""Backtest report: the two starting cost profiles (Binance perpetual and Binance spot).

Values decided for the start (engine part 6): the base Binance fees (VIP 0), slippage 0.05% on BTC and ETH and
0.08% on SOL, quantity step and minimum from the Binance market rules. A worse case is tested with the slippage
multiplier of each run. Profiles will be edited from the admin page "Profili costi" (next step).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-05
"""

import json
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SLIPPAGES = {"BTC": "0.0005", "ETH": "0.0005", "SOL": "0.0008"}
NOTE = "Starting values: base fees (VIP 0); check steps and minimums against the exchange before real trading."
PROFILES = [
    {
        "name": "Binance perpetual",
        "market_type": "perpetual",
        "maker_fee": "0.0002",
        "taker_fee": "0.0005",
        "quantity_rules": {
            "BTC": {"step": "0.001", "minimum": "0.001"},
            "ETH": {"step": "0.001", "minimum": "0.001"},
            "SOL": {"step": "1", "minimum": "1"},
        },
    },
    {
        "name": "Binance spot",
        "market_type": "spot",
        "maker_fee": "0.001",
        "taker_fee": "0.001",
        "quantity_rules": {
            "BTC": {"step": "0.00001", "minimum": "0.00001"},
            "ETH": {"step": "0.0001", "minimum": "0.0001"},
            "SOL": {"step": "0.001", "minimum": "0.001"},
        },
    },
]

INSERT = sa.text(
    "INSERT INTO cost_profiles (name, market_type, maker_fee, taker_fee, default_slippage, slippages, quantity_rules, note) "
    "VALUES (:name, CAST(:market_type AS market_type), CAST(:maker_fee AS numeric), CAST(:taker_fee AS numeric), "
    "CAST(:default_slippage AS numeric), "
    "CAST(:slippages AS jsonb), CAST(:quantity_rules AS jsonb), :note) ON CONFLICT (name) DO NOTHING"
)


def upgrade() -> None:
    for profile in PROFILES:
        values = {
            **profile,
            "default_slippage": "0.0008",
            "slippages": json.dumps(SLIPPAGES),
            "quantity_rules": json.dumps(profile["quantity_rules"]),
            "note": NOTE,
        }
        op.execute(INSERT.bindparams(**values))


def downgrade() -> None:
    names = ", ".join(f"'{profile['name']}'" for profile in PROFILES)
    op.execute(f"DELETE FROM cost_profiles WHERE name IN ({names})")
