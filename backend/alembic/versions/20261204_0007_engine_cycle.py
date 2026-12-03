"""Engine cycle: new event kind `stop_moved`, highest and lowest price of each position since it opened.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-04
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_EVENT_KINDS = (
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


def upgrade() -> None:
    op.execute("ALTER TYPE engine_event_kind ADD VALUE IF NOT EXISTS 'stop_moved' AFTER 'stop_hit'")
    for column in ("highest_price", "lowest_price"):
        op.add_column("engine_positions", sa.Column(column, sa.Numeric(), nullable=True))
        op.execute(f"UPDATE engine_positions SET {column} = entry_price")
        op.alter_column("engine_positions", column, nullable=False)


def downgrade() -> None:
    op.drop_column("engine_positions", "lowest_price")
    op.drop_column("engine_positions", "highest_price")
    # Postgres cannot drop one value of an enum: the type is rebuilt without it.
    op.execute("DELETE FROM engine_events WHERE kind = 'stop_moved'")
    op.execute("ALTER TYPE engine_event_kind RENAME TO engine_event_kind_old")
    values = ", ".join(f"'{kind}'" for kind in OLD_EVENT_KINDS)
    op.execute(f"CREATE TYPE engine_event_kind AS ENUM ({values})")
    op.execute("ALTER TABLE engine_events ALTER COLUMN kind TYPE engine_event_kind USING kind::text::engine_event_kind")
    op.execute("DROP TYPE engine_event_kind_old")
