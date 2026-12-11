"""Inventory Transaction ledger SQLAlchemy ORM model."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class InventoryTransaction(Base):
    """Immutable audit ledger entry for every raw material or finished product stock movement."""

    __tablename__ = "inventory_transactions"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_inv_tx_quantity_positive"),
        CheckConstraint("quantity_before >= 0", name="ck_inv_tx_quantity_before_non_negative"),
        CheckConstraint("quantity_after >= 0", name="ck_inv_tx_quantity_after_non_negative"),
        CheckConstraint(
            "(item_type = 'RAW_MATERIAL' AND raw_material_id IS NOT NULL AND product_id IS NULL) "
            "OR (item_type = 'FINISHED_PRODUCT' AND product_id IS NOT NULL AND raw_material_id IS NULL)",
            name="ck_inv_tx_single_item_target",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    raw_material_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("raw_materials.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    product_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    quantity_before: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    quantity_after: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    reference_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    performed_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    raw_material: Mapped["RawMaterial | None"] = relationship(
        "RawMaterial",
        back_populates="inventory_transactions",
    )
    product: Mapped["Product | None"] = relationship(
        "Product",
        back_populates="inventory_transactions",
    )
    performed_by: Mapped["User | None"] = relationship(
        "User",
        back_populates="inventory_transactions",
    )
