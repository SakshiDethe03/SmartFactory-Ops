"""Milestone 3 schema: boms, bom_items, production_orders, material_consumptions, quality_inspections.

Revision ID: 0003_milestone3_production_qc
Revises: 0002_milestone2_procurement
Create Date: 2026-12-11 15:35:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_milestone3_production_qc"
down_revision: str | Sequence[str] | None = "0002_milestone2_procurement"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create Milestone 3 BOM, Production, Material Consumption, and Quality Inspection tables."""
    op.create_table(
        "boms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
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
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "version", name="uq_bom_product_version"),
    )
    op.create_index(op.f("ix_boms_created_by_id"), "boms", ["created_by_id"], unique=False)
    op.create_index(op.f("ix_boms_id"), "boms", ["id"], unique=False)
    op.create_index(op.f("ix_boms_is_active"), "boms", ["is_active"], unique=False)
    op.create_index(op.f("ix_boms_product_id"), "boms", ["product_id"], unique=False)

    op.create_table(
        "bom_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("bom_id", sa.Integer(), nullable=False),
        sa.Column("raw_material_id", sa.Integer(), nullable=False),
        sa.Column("quantity_per_unit", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("notes", sa.String(length=255), nullable=True),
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
        sa.CheckConstraint("quantity_per_unit > 0", name="ck_bom_items_qty_positive"),
        sa.ForeignKeyConstraint(["bom_id"], ["boms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["raw_material_id"], ["raw_materials.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bom_id", "raw_material_id", name="uq_bom_item_material"),
    )
    op.create_index(op.f("ix_bom_items_bom_id"), "bom_items", ["bom_id"], unique=False)
    op.create_index(op.f("ix_bom_items_id"), "bom_items", ["id"], unique=False)
    op.create_index(op.f("ix_bom_items_raw_material_id"), "bom_items", ["raw_material_id"], unique=False)

    op.create_table(
        "production_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_number", sa.String(length=64), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("bom_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("quantity_planned", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_produced", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_passed", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_failed", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_scrapped", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("bom_consumed", sa.Boolean(), nullable=False),
        sa.Column("planned_start_date", sa.Date(), nullable=True),
        sa.Column("planned_end_date", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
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
        sa.CheckConstraint("quantity_planned > 0", name="ck_prod_orders_qty_planned_positive"),
        sa.CheckConstraint("quantity_produced >= 0", name="ck_prod_orders_qty_produced_non_negative"),
        sa.CheckConstraint("quantity_passed >= 0", name="ck_prod_orders_qty_passed_non_negative"),
        sa.CheckConstraint("quantity_failed >= 0", name="ck_prod_orders_qty_failed_non_negative"),
        sa.CheckConstraint("quantity_scrapped >= 0", name="ck_prod_orders_qty_scrapped_non_negative"),
        sa.CheckConstraint(
            "quantity_passed + quantity_failed + quantity_scrapped <= quantity_produced",
            name="ck_prod_orders_qc_le_produced",
        ),
        sa.ForeignKeyConstraint(["bom_id"], ["boms.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_production_orders_bom_id"), "production_orders", ["bom_id"], unique=False)
    op.create_index(op.f("ix_production_orders_created_by_id"), "production_orders", ["created_by_id"], unique=False)
    op.create_index(op.f("ix_production_orders_id"), "production_orders", ["id"], unique=False)
    op.create_index(op.f("ix_production_orders_order_number"), "production_orders", ["order_number"], unique=True)
    op.create_index(op.f("ix_production_orders_product_id"), "production_orders", ["product_id"], unique=False)
    op.create_index(op.f("ix_production_orders_status"), "production_orders", ["status"], unique=False)

    op.create_table(
        "material_consumptions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("production_order_id", sa.Integer(), nullable=False),
        sa.Column("raw_material_id", sa.Integer(), nullable=False),
        sa.Column("quantity_consumed", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("consumed_by_id", sa.Integer(), nullable=True),
        sa.Column(
            "consumed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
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
        sa.CheckConstraint("quantity_consumed > 0", name="ck_mat_consumption_qty_positive"),
        sa.ForeignKeyConstraint(["consumed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["raw_material_id"], ["raw_materials.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index(op.f("ix_material_consumptions_consumed_by_id"), "material_consumptions", ["consumed_by_id"], unique=False)
    op.create_index(op.f("ix_material_consumptions_id"), "material_consumptions", ["id"], unique=False)
    op.create_index(op.f("ix_material_consumptions_production_order_id"), "material_consumptions", ["production_order_id"], unique=False)
    op.create_index(op.f("ix_material_consumptions_raw_material_id"), "material_consumptions", ["raw_material_id"], unique=False)

    op.create_table(
        "quality_inspections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("inspection_number", sa.String(length=64), nullable=False),
        sa.Column("production_order_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("inspector_id", sa.Integer(), nullable=True),
        sa.Column("quantity_inspected", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_passed", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_failed", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_scrapped", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("result", sa.String(length=32), nullable=False),
        sa.Column("defect_notes", sa.Text(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column(
            "inspected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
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
        sa.CheckConstraint("quantity_inspected > 0", name="ck_qc_qty_inspected_positive"),
        sa.CheckConstraint("quantity_passed >= 0", name="ck_qc_qty_passed_non_negative"),
        sa.CheckConstraint("quantity_failed >= 0", name="ck_qc_qty_failed_non_negative"),
        sa.CheckConstraint("quantity_scrapped >= 0", name="ck_qc_qty_scrapped_non_negative"),
        sa.CheckConstraint(
            "quantity_passed + quantity_failed + quantity_scrapped = quantity_inspected",
            name="ck_qc_quantities_balance",
        ),
        sa.ForeignKeyConstraint(["inspector_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index(op.f("ix_quality_inspections_id"), "quality_inspections", ["id"], unique=False)
    op.create_index(op.f("ix_quality_inspections_inspection_number"), "quality_inspections", ["inspection_number"], unique=True)
    op.create_index(op.f("ix_quality_inspections_inspector_id"), "quality_inspections", ["inspector_id"], unique=False)
    op.create_index(op.f("ix_quality_inspections_product_id"), "quality_inspections", ["product_id"], unique=False)
    op.create_index(op.f("ix_quality_inspections_production_order_id"), "quality_inspections", ["production_order_id"], unique=False)
    op.create_index(op.f("ix_quality_inspections_result"), "quality_inspections", ["result"], unique=False)


def downgrade() -> None:
    """Drop Milestone 3 tables."""
    op.drop_table("quality_inspections")
    op.drop_table("material_consumptions")
    op.drop_table("production_orders")
    op.drop_table("bom_items")
    op.drop_table("boms")
