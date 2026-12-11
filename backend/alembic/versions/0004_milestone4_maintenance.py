"""Milestone 4 schema: machines and maintenance_logs.

Revision ID: 0004_milestone4_maintenance
Revises: 0003_milestone3_production_qc
Create Date: 2026-12-11 15:42:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_milestone4_maintenance"
down_revision: str | Sequence[str] | None = "0003_milestone3_production_qc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create Milestone 4 machine registry and maintenance log tables."""
    op.create_table(
        "machines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("machine_code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("machine_type", sa.String(length=80), nullable=False),
        sa.Column("location", sa.String(length=120), nullable=True),
        sa.Column("manufacturer", sa.String(length=120), nullable=True),
        sa.Column("model_number", sa.String(length=80), nullable=True),
        sa.Column("serial_number", sa.String(length=80), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=True),
        sa.Column("last_maintenance_date", sa.Date(), nullable=True),
        sa.Column("next_maintenance_date", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("serial_number"),
    )
    op.create_index(op.f("ix_machines_id"), "machines", ["id"], unique=False)
    op.create_index(op.f("ix_machines_is_active"), "machines", ["is_active"], unique=False)
    op.create_index(op.f("ix_machines_machine_code"), "machines", ["machine_code"], unique=True)
    op.create_index(op.f("ix_machines_machine_type"), "machines", ["machine_type"], unique=False)
    op.create_index(op.f("ix_machines_name"), "machines", ["name"], unique=False)
    op.create_index(op.f("ix_machines_next_maintenance_date"), "machines", ["next_maintenance_date"], unique=False)
    op.create_index(op.f("ix_machines_status"), "machines", ["status"], unique=False)

    op.create_table(
        "maintenance_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("log_number", sa.String(length=64), nullable=False),
        sa.Column("machine_id", sa.Integer(), nullable=False),
        sa.Column("maintenance_type", sa.String(length=32), nullable=False),
        sa.Column("priority", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("scheduled_date", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("downtime_hours", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("cost", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("performed_by_id", sa.Integer(), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("cost >= 0", name="ck_maintenance_logs_cost_non_negative"),
        sa.CheckConstraint("downtime_hours >= 0", name="ck_maintenance_logs_downtime_non_negative"),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["performed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_maintenance_logs_id"), "maintenance_logs", ["id"], unique=False)
    op.create_index(op.f("ix_maintenance_logs_log_number"), "maintenance_logs", ["log_number"], unique=True)
    op.create_index(op.f("ix_maintenance_logs_machine_id"), "maintenance_logs", ["machine_id"], unique=False)
    op.create_index(op.f("ix_maintenance_logs_maintenance_type"), "maintenance_logs", ["maintenance_type"], unique=False)
    op.create_index(op.f("ix_maintenance_logs_performed_by_id"), "maintenance_logs", ["performed_by_id"], unique=False)
    op.create_index(op.f("ix_maintenance_logs_priority"), "maintenance_logs", ["priority"], unique=False)
    op.create_index(op.f("ix_maintenance_logs_scheduled_date"), "maintenance_logs", ["scheduled_date"], unique=False)
    op.create_index(op.f("ix_maintenance_logs_status"), "maintenance_logs", ["status"], unique=False)


def downgrade() -> None:
    """Drop Milestone 4 machine maintenance tables."""
    op.drop_table("maintenance_logs")
    op.drop_table("machines")
