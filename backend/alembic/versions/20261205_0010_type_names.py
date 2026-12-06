"""Clearer names: every enum ends in "type" or "status", and "kind" columns say what they hold.

Columns: engine_runs.kind -> run_type, engine_events.kind -> event_type, data_anomalies.kind -> anomaly_type,
jobs.kind and engine_commands.kind -> message_type, engine_positions.side -> direction (long/short; orders keep
`side` for buy/sell, as exchanges call it). The expiry value "market" of limit orders becomes "switch_to_market".
No data is lost: only names change.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-05
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (old, new) Postgres enum type names
TYPES = [
    ("run_kind", "run_type"),
    ("engine_event_kind", "event_type"),
    ("anomaly_kind", "anomaly_type"),
    ("position_side", "direction_type"),
    ("order_side", "order_side_type"),
    ("order_purpose", "order_purpose_type"),
    ("order_on_expiry", "expiry_type"),
    ("position_close_reason", "close_reason_type"),
    ("user_role", "role_type"),
]
# (table, old column, new column)
COLUMNS = [
    ("engine_runs", "kind", "run_type"),
    ("engine_events", "kind", "event_type"),
    ("data_anomalies", "kind", "anomaly_type"),
    ("jobs", "kind", "message_type"),
    ("engine_commands", "kind", "message_type"),
    ("engine_positions", "side", "direction"),
]


def upgrade() -> None:
    for old, new in TYPES:
        op.execute(f"ALTER TYPE {old} RENAME TO {new}")
    for table, old, new in COLUMNS:
        op.alter_column(table, old, new_column_name=new)
    op.execute("ALTER TYPE expiry_type RENAME VALUE 'market' TO 'switch_to_market'")


def downgrade() -> None:
    op.execute("ALTER TYPE expiry_type RENAME VALUE 'switch_to_market' TO 'market'")
    for table, old, new in COLUMNS:
        op.alter_column(table, new, new_column_name=old)
    for old, new in TYPES:
        op.execute(f"ALTER TYPE {new} RENAME TO {old}")
