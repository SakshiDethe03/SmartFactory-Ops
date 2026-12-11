"""Quality Inspection SQLAlchemy ORM model."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class QualityInspection(TimestampMixin, Base):
    """Quality inspection record validating finished goods from a Production Order."""

    __tablename__ = "quality_inspections"
    __table_args__ = (
        CheckConstraint("quantity_inspected > 0", name="ck_qc_qty_inspected_positive"),
        CheckConstraint("quantity_passed >= 0", name="ck_qc_qty_passed_non_negative"),
        CheckConstraint("quantity_failed >= 0", name="ck_qc_qty_failed_non_negative"),
        CheckConstraint("quantity_scrapped >= 0", name="ck_qc_qty_scrapped_non_negative"),
        CheckConstraint(
            "quantity_passed + quantity_failed + quantity_scrapped = quantity_inspected",
            name="ck_qc_quantities_balance",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    production_order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("production_orders.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    inspector_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quantity_inspected: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    quantity_passed: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    quantity_failed: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    quantity_scrapped: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    result: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    defect_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    inspected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )

    production_order: Mapped["ProductionOrder"] = relationship(
        "ProductionOrder",
        back_populates="quality_inspections",
    )
    product: Mapped["Product"] = relationship("Product")
    inspector: Mapped["User | None"] = relationship("User")
