"""Production Order and Material Consumption SQLAlchemy ORM models."""

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ProductionOrderStatus
from app.db.base import Base, TimestampMixin


class ProductionOrder(TimestampMixin, Base):
    """Manufacturing work order for producing finished goods using a BOM."""

    __tablename__ = "production_orders"
    __table_args__ = (
        CheckConstraint("quantity_planned > 0", name="ck_prod_orders_qty_planned_positive"),
        CheckConstraint("quantity_produced >= 0", name="ck_prod_orders_qty_produced_non_negative"),
        CheckConstraint("quantity_passed >= 0", name="ck_prod_orders_qty_passed_non_negative"),
        CheckConstraint("quantity_failed >= 0", name="ck_prod_orders_qty_failed_non_negative"),
        CheckConstraint("quantity_scrapped >= 0", name="ck_prod_orders_qty_scrapped_non_negative"),
        CheckConstraint(
            "quantity_passed + quantity_failed + quantity_scrapped <= quantity_produced",
            name="ck_prod_orders_qc_le_produced",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    bom_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("boms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=ProductionOrderStatus.PLANNED.value,
        index=True,
    )
    quantity_planned: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    quantity_produced: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    quantity_passed: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    quantity_failed: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    quantity_scrapped: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
        default=Decimal("0.0000"),
    )
    bom_consumed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    planned_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    planned_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    product: Mapped["Product"] = relationship("Product")
    bom: Mapped["BOM"] = relationship("BOM")
    created_by: Mapped["User | None"] = relationship("User")
    consumptions: Mapped[list["MaterialConsumption"]] = relationship(
        "MaterialConsumption",
        back_populates="production_order",
        order_by="MaterialConsumption.id",
    )
    quality_inspections: Mapped[list["QualityInspection"]] = relationship(
        "QualityInspection",
        back_populates="production_order",
        order_by="QualityInspection.id",
    )


class MaterialConsumption(TimestampMixin, Base):
    """Audit record of raw material consumed by a Production Order."""

    __tablename__ = "material_consumptions"
    __table_args__ = (
        CheckConstraint("quantity_consumed > 0", name="ck_mat_consumption_qty_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    production_order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("production_orders.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    raw_material_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("raw_materials.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity_consumed: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    consumed_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    consumed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    production_order: Mapped[ProductionOrder] = relationship(
        "ProductionOrder",
        back_populates="consumptions",
    )
    raw_material: Mapped["RawMaterial"] = relationship("RawMaterial")
    consumed_by: Mapped["User | None"] = relationship("User")
