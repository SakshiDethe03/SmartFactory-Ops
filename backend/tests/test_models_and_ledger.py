"""Tests for Milestone 1 ORM models, constraints, relationships, and Alembic migrations."""

from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import (
    InventoryItemType,
    InventoryTransactionType,
    ReferenceDocumentType,
    RoleName,
)
from app.models.inventory_transaction import InventoryTransaction
from app.models.product import Product
from app.models.raw_material import RawMaterial


def test_raw_material_product_and_inventory_transaction_models(
    db_session: Session,
    user_factory,
) -> None:
    """Verify RawMaterial, Product, and InventoryTransaction persistence and relationships."""
    manager = user_factory(
        email="stock@smartfactory.com",
        username="stockmgr",
        role_name=RoleName.INVENTORY_MANAGER,
    )

    steel = RawMaterial(
        sku="RM-STEEL-001",
        name="Cold Rolled Steel Sheet",
        category="Metals",
        unit_of_measure="kg",
        current_stock=Decimal("250.0000"),
        reorder_level=Decimal("50.0000"),
        unit_cost=Decimal("4.2500"),
    )
    gearbox = Product(
        sku="FG-GEAR-100",
        name="Industrial Gearbox Assembly",
        category="Powertrain",
        unit_of_measure="pcs",
        current_stock=Decimal("12.0000"),
        minimum_stock_level=Decimal("5.0000"),
        standard_cost=Decimal("120.0000"),
        selling_price=Decimal("210.0000"),
    )
    db_session.add_all([steel, gearbox])
    db_session.commit()
    db_session.refresh(steel)
    db_session.refresh(gearbox)

    rm_tx = InventoryTransaction(
        item_type=InventoryItemType.RAW_MATERIAL.value,
        raw_material_id=steel.id,
        transaction_type=InventoryTransactionType.RECEIPT.value,
        quantity=Decimal("250.0000"),
        quantity_before=Decimal("0.0000"),
        quantity_after=Decimal("250.0000"),
        reference_type=ReferenceDocumentType.GOODS_RECEIPT.value,
        reference_id=101,
        idempotency_key="GRN-101-RM-STEEL-001",
        notes="Initial goods receipt",
        performed_by_id=manager.id,
    )
    fg_tx = InventoryTransaction(
        item_type=InventoryItemType.FINISHED_PRODUCT.value,
        product_id=gearbox.id,
        transaction_type=InventoryTransactionType.PRODUCTION_OUTPUT.value,
        quantity=Decimal("12.0000"),
        quantity_before=Decimal("0.0000"),
        quantity_after=Decimal("12.0000"),
        reference_type=ReferenceDocumentType.PRODUCTION_ORDER.value,
        reference_id=501,
        idempotency_key="PO-501-FG-GEAR-100",
        performed_by_id=manager.id,
    )
    db_session.add_all([rm_tx, fg_tx])
    db_session.commit()

    db_session.refresh(steel)
    db_session.refresh(gearbox)
    db_session.refresh(manager)

    assert len(steel.inventory_transactions) == 1
    assert len(gearbox.inventory_transactions) == 1
    assert len(manager.inventory_transactions) == 2
    assert steel.inventory_transactions[0].performed_by.username == "stockmgr"


def test_inventory_database_constraints_prevent_negative_stock_and_duplicates(
    db_session: Session,
) -> None:
    """Database constraints enforce non-negative stock, positive quantities, and idempotency."""
    # Negative stock on RawMaterial must fail
    bad_rm = RawMaterial(
        sku="RM-BAD-01",
        name="Negative Material",
        current_stock=Decimal("-1.0000"),
    )
    db_session.add(bad_rm)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Negative stock on Product must fail
    bad_prod = Product(
        sku="FG-BAD-01",
        name="Negative Product",
        current_stock=Decimal("-5.0000"),
    )
    db_session.add(bad_prod)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Create valid RawMaterial for transaction checks
    valid_rm = RawMaterial(
        sku="RM-VALID-01",
        name="Copper Wire",
        current_stock=Decimal("100.0000"),
    )
    db_session.add(valid_rm)
    db_session.commit()
    db_session.refresh(valid_rm)

    # Zero quantity transaction must fail
    zero_tx = InventoryTransaction(
        item_type=InventoryItemType.RAW_MATERIAL.value,
        raw_material_id=valid_rm.id,
        transaction_type=InventoryTransactionType.CONSUMPTION.value,
        quantity=Decimal("0.0000"),
        quantity_before=Decimal("100.0000"),
        quantity_after=Decimal("100.0000"),
    )
    db_session.add(zero_tx)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Mismatched item_type and foreign key must fail
    mismatch_tx = InventoryTransaction(
        item_type=InventoryItemType.FINISHED_PRODUCT.value,
        raw_material_id=valid_rm.id,
        transaction_type=InventoryTransactionType.RECEIPT.value,
        quantity=Decimal("10.0000"),
        quantity_before=Decimal("0.0000"),
        quantity_after=Decimal("10.0000"),
    )
    db_session.add(mismatch_tx)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Duplicate idempotency_key must fail (prevents duplicate stock deductions)
    tx1 = InventoryTransaction(
        item_type=InventoryItemType.RAW_MATERIAL.value,
        raw_material_id=valid_rm.id,
        transaction_type=InventoryTransactionType.CONSUMPTION.value,
        quantity=Decimal("10.0000"),
        quantity_before=Decimal("100.0000"),
        quantity_after=Decimal("90.0000"),
        idempotency_key="DEDUCT-WO-10-RM-1",
    )
    tx2 = InventoryTransaction(
        item_type=InventoryItemType.RAW_MATERIAL.value,
        raw_material_id=valid_rm.id,
        transaction_type=InventoryTransactionType.CONSUMPTION.value,
        quantity=Decimal("10.0000"),
        quantity_before=Decimal("90.0000"),
        quantity_after=Decimal("80.0000"),
        idempotency_key="DEDUCT-WO-10-RM-1",
    )
    db_session.add(tx1)
    db_session.commit()
    db_session.add(tx2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_alembic_upgrade_and_downgrade_all_migrations(tmp_path: Path, monkeypatch) -> None:
    """Verify Alembic migrations cleanly upgrade to head and downgrade to base."""
    db_file = tmp_path / "alembic_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    # env.py reads settings.DATABASE_URL, so patch it for this migration test
    from app.core import config as app_config

    monkeypatch.setattr(app_config.settings, "DATABASE_URL", db_url)

    command.upgrade(alembic_cfg, "head")

    from sqlalchemy import create_engine

    engine = create_engine(db_url)
    tables = set(inspect(engine).get_table_names())
    assert {
        "roles",
        "users",
        "raw_materials",
        "products",
        "inventory_transactions",
        "suppliers",
        "purchase_orders",
        "purchase_order_items",
        "goods_receipts",
        "goods_receipt_items",
        "boms",
        "bom_items",
        "production_orders",
        "material_consumptions",
        "quality_inspections",
        "machines",
        "maintenance_logs",
        "alembic_version",
    }.issubset(tables)
    engine.dispose()

    command.downgrade(alembic_cfg, "base")

    engine = create_engine(db_url)
    tables_after_downgrade = set(inspect(engine).get_table_names())
    assert "roles" not in tables_after_downgrade
    assert "suppliers" not in tables_after_downgrade
    assert "purchase_orders" not in tables_after_downgrade
    assert "goods_receipts" not in tables_after_downgrade
    engine.dispose()
