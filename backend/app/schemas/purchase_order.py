"""Pydantic schemas for Procurement & Purchase Orders."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.constants import PurchaseOrderStatus


class PurchaseOrderItemCreate(BaseModel):
    """Line item payload when creating or updating a Purchase Order."""

    raw_material_id: int = Field(..., ge=1)
    quantity_ordered: Decimal = Field(..., gt=0)
    unit_price: Decimal | None = Field(
        default=None,
        ge=0,
        description="Optional unit price; defaults to raw material unit_cost if omitted.",
    )


class PurchaseOrderCreate(BaseModel):
    """Payload to create a Purchase Order in DRAFT status."""

    po_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="Optional PO number; auto-generated if omitted.",
    )
    supplier_id: int = Field(..., ge=1)
    order_date: date | None = None
    expected_delivery_date: date | None = None
    notes: str | None = None
    items: list[PurchaseOrderItemCreate] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_unique_materials(self) -> "PurchaseOrderCreate":
        """Ensure each raw material appears at most once per Purchase Order."""
        material_ids = [item.raw_material_id for item in self.items]
        if len(material_ids) != len(set(material_ids)):
            raise ValueError("Duplicate raw_material_id entries are not allowed in a Purchase Order")
        if (
            self.order_date is not None
            and self.expected_delivery_date is not None
            and self.expected_delivery_date < self.order_date
        ):
            raise ValueError("expected_delivery_date cannot be earlier than order_date")
        return self


class PurchaseOrderUpdate(BaseModel):
    """Payload to update a Purchase Order while in DRAFT status."""

    expected_delivery_date: date | None = None
    notes: str | None = None
    items: list[PurchaseOrderItemCreate] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_unique_materials(self) -> "PurchaseOrderUpdate":
        """Ensure replacement line items do not duplicate raw materials."""
        if self.items is not None:
            material_ids = [item.raw_material_id for item in self.items]
            if len(material_ids) != len(set(material_ids)):
                raise ValueError("Duplicate raw_material_id entries are not allowed in a Purchase Order")
        return self


class PurchaseOrderItemResponse(BaseModel):
    """Serialized Purchase Order line item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    raw_material_id: int
    raw_material_sku: str
    raw_material_name: str
    unit_of_measure: str
    quantity_ordered: Decimal
    quantity_received: Decimal
    quantity_remaining: Decimal
    unit_price: Decimal
    line_total: Decimal


class PurchaseOrderResponse(BaseModel):
    """Serialized Purchase Order header and line items."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    po_number: str
    supplier_id: int
    supplier_code: str
    supplier_name: str
    status: PurchaseOrderStatus
    order_date: date
    expected_delivery_date: date | None = None
    total_amount: Decimal
    notes: str | None = None
    created_by_id: int | None = None
    approved_by_id: int | None = None
    approved_at: datetime | None = None
    items: list[PurchaseOrderItemResponse]
    created_at: datetime
    updated_at: datetime
