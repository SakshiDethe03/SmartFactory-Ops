"""Bill of Materials (BOM) and BOM Item SQLAlchemy ORM models."""

from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class BOM(TimestampMixin, Base):
    """Bill of Materials defining raw material recipe for a finished product."""

    __tablename__ = "boms"
    __table_args__ = (
        UniqueConstraint("product_id", "version", name="uq_bom_product_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0")
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    product: Mapped["Product"] = relationship("Product")
    created_by: Mapped["User | None"] = relationship("User")
    items: Mapped[list["BOMItem"]] = relationship(
        "BOMItem",
        back_populates="bom",
        cascade="all, delete-orphan",
        order_by="BOMItem.id",
    )


class BOMItem(TimestampMixin, Base):
    """Component line item inside a Bill of Materials."""

    __tablename__ = "bom_items"
    __table_args__ = (
        CheckConstraint("quantity_per_unit > 0", name="ck_bom_items_qty_positive"),
        UniqueConstraint("bom_id", "raw_material_id", name="uq_bom_item_material"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bom_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("boms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    raw_material_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("raw_materials.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity_per_unit: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    bom: Mapped[BOM] = relationship("BOM", back_populates="items")
    raw_material: Mapped["RawMaterial"] = relationship("RawMaterial")
