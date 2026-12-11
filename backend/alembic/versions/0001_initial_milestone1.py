"""Initial Milestone 1 schema: roles, users, raw_materials, products, inventory_transactions.

Revision ID: 0001_initial_milestone1
Revises:
Create Date: 2026-12-11 14:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_milestone1"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create Milestone 1 core tables and constraints."""
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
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
    )
    op.create_index(op.f("ix_roles_id"), "roles", ["id"], unique=False)
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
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
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)
    op.create_index(op.f("ix_users_is_active"), "users", ["is_active"], unique=False)
    op.create_index(op.f("ix_users_role_id"), "users", ["role_id"], unique=False)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    op.create_table(
        "raw_materials",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=True),
        sa.Column("unit_of_measure", sa.String(length=32), nullable=False),
        sa.Column("current_stock", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("reorder_level", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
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
        sa.CheckConstraint("current_stock >= 0", name="ck_raw_materials_current_stock_non_negative"),
        sa.CheckConstraint("reorder_level >= 0", name="ck_raw_materials_reorder_level_non_negative"),
        sa.CheckConstraint("unit_cost >= 0", name="ck_raw_materials_unit_cost_non_negative"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_raw_materials_category"), "raw_materials", ["category"], unique=False)
    op.create_index(op.f("ix_raw_materials_id"), "raw_materials", ["id"], unique=False)
    op.create_index(op.f("ix_raw_materials_is_active"), "raw_materials", ["is_active"], unique=False)
    op.create_index(op.f("ix_raw_materials_name"), "raw_materials", ["name"], unique=False)
    op.create_index(op.f("ix_raw_materials_sku"), "raw_materials", ["sku"], unique=True)

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=True),
        sa.Column("unit_of_measure", sa.String(length=32), nullable=False),
        sa.Column("current_stock", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("minimum_stock_level", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("standard_cost", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("selling_price", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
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
        sa.CheckConstraint("current_stock >= 0", name="ck_products_current_stock_non_negative"),
        sa.CheckConstraint("minimum_stock_level >= 0", name="ck_products_min_stock_non_negative"),
        sa.CheckConstraint("standard_cost >= 0", name="ck_products_standard_cost_non_negative"),
        sa.CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_negative"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_products_category"), "products", ["category"], unique=False)
    op.create_index(op.f("ix_products_id"), "products", ["id"], unique=False)
    op.create_index(op.f("ix_products_is_active"), "products", ["is_active"], unique=False)
    op.create_index(op.f("ix_products_name"), "products", ["name"], unique=False)
    op.create_index(op.f("ix_products_sku"), "products", ["sku"], unique=True)

    op.create_table(
        "inventory_transactions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_type", sa.String(length=32), nullable=False),
        sa.Column("raw_material_id", sa.Integer(), nullable=True),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("transaction_type", sa.String(length=32), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_before", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("quantity_after", sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column("reference_type", sa.String(length=64), nullable=True),
        sa.Column("reference_id", sa.Integer(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("performed_by_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_inv_tx_quantity_positive"),
        sa.CheckConstraint("quantity_before >= 0", name="ck_inv_tx_quantity_before_non_negative"),
        sa.CheckConstraint("quantity_after >= 0", name="ck_inv_tx_quantity_after_non_negative"),
        sa.CheckConstraint(
            "(item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL AND product_id IS NULL) "
            "OR (item_type = 'FINISHED_PRODUCT' AND product_id IS NOT NULL AND raw_material_id IS NULL)",
            name="ck_inv_tx_single_item_target",
        ),
        sa.ForeignKeyConstraint(["performed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["raw_material_id"], ["raw_materials.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index(op.f("ix_inventory_transactions_created_at"), "inventory_transactions", ["created_at"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_id"), "inventory_transactions", ["id"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_item_type"), "inventory_transactions", ["item_type"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_performed_by_id"), "inventory_transactions", ["performed_by_id"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_product_id"), "inventory_transactions", ["product_id"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_raw_material_id"), "inventory_transactions", ["raw_material_id"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_reference_id"), "inventory_transactions", ["reference_id"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_reference_type"), "inventory_transactions", ["reference_type"], unique=False)
    op.create_index(op.f("ix_inventory_transactions_transaction_type"), "inventory_transactions", ["transaction_type"], unique=False)


def downgrade() -> None:
    """Drop Milestone 1 core tables."""
    op.drop_table("inventory_transactions")
    op.drop_table("products")
    op.drop_table("raw_materials")
    op.drop_table("users")
    op.drop_table("roles")
