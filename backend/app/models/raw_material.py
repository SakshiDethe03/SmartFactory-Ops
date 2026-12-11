"""Raw Material inventory SQLAlchemy ORM model."""

from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class RawMaterial(TimestampMixin, Base):
    """Raw material tracked in raw material inventory and consumed in production."""

    __tablename__ = "raw_materials"
    __table_args__ = (
        CheckConstraint("current_stock >= 0", name="ck_raw_materials_current_stock_non_negative"),
        CheckConstraint("reorder_level >= 0", name="ck_raw_materials_reorder_level_non_negative"),
        CheckConstraint("unit_cost >= 0", name="ck_raw_materials_unit_cost_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sku: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    unit_of_measure: Mapped[str] = mapped_column(String(32), nullable=False, default="kg")
    current_stock: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    reorder_level: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    inventory_transactions: Mapped[list["InventoryTransaction"]] = relationship(
        "InventoryTransaction",
        back_populates="raw_material",
    )
