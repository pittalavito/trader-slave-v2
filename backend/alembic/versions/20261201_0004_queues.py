"""Stored queues: engine_commands moves onto the shared queue columns, new `jobs` table for long jobs.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

command_kind = postgresql.ENUM("start", "stop", "emergency_stop", "reload", name="engine_command_kind", create_type=False)
command_status = postgresql.ENUM("pending", "done", "failed", name="engine_command_status", create_type=False)


def _queue_columns() -> list[sa.Column[object]]:
    """Columns of app.core.queue.QueueMessage, for a new queue table."""
    return [
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("run_after", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.String(2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    # engine_commands: kind and status become plain text (each queue defines its own kinds in code).
    op.alter_column("engine_commands", "kind", type_=sa.String(64), postgresql_using="kind::text")
    op.execute("ALTER TABLE engine_commands ALTER COLUMN status DROP DEFAULT")
    op.alter_column("engine_commands", "status", type_=sa.String(20), postgresql_using="status::text", server_default="pending")
    op.alter_column("engine_commands", "processed_at", new_column_name="finished_at")
    op.add_column("engine_commands", sa.Column("attempts", sa.Integer(), server_default="0", nullable=False))
    op.add_column("engine_commands", sa.Column("run_after", sa.DateTime(timezone=True), nullable=True))
    op.add_column("engine_commands", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE engine_commands SET attempts = 1 WHERE status <> 'pending'")
    command_kind.drop(op.get_bind(), checkfirst=True)
    command_status.drop(op.get_bind(), checkfirst=True)

    op.create_table(
        "jobs",
        *_queue_columns(),
        sa.Column("progress_done", sa.Integer(), server_default="0", nullable=False),
        sa.Column("progress_total", sa.Integer(), server_default="0", nullable=False),
        sa.Column("progress_label", sa.String(200), nullable=True),
        sa.Column("progress_counts", postgresql.JSONB(), server_default="{}", nullable=False),
        sa.Column("stop_requested", sa.Boolean(), server_default="false", nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_jobs"),
    )
    op.create_index("ix_jobs_status", "jobs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_table("jobs")

    command_kind.create(op.get_bind(), checkfirst=True)
    command_status.create(op.get_bind(), checkfirst=True)
    # Statuses that did not exist before go back to the closest old one.
    op.execute("UPDATE engine_commands SET status = 'pending' WHERE status = 'running'")
    op.execute("UPDATE engine_commands SET status = 'failed' WHERE status = 'stopped'")
    op.drop_column("engine_commands", "started_at")
    op.drop_column("engine_commands", "run_after")
    op.drop_column("engine_commands", "attempts")
    op.alter_column("engine_commands", "finished_at", new_column_name="processed_at")
    op.execute("ALTER TABLE engine_commands ALTER COLUMN status DROP DEFAULT")
    op.alter_column("engine_commands", "status", type_=command_status, postgresql_using="status::engine_command_status")
    op.execute("ALTER TABLE engine_commands ALTER COLUMN status SET DEFAULT 'pending'")
    op.alter_column("engine_commands", "kind", type_=command_kind, postgresql_using="kind::engine_command_kind")
