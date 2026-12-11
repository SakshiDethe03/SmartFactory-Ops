"""Pydantic schemas for Goods Receipts."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GoodsReceiptItemCreate(BaseModel):
    """Line item payload when receiving goods against a Purchase Order."""

    purchase_order_item_id: int = Field(..., ge=1)
    quantity_received: Decimal = Field(..., gt=0)


class GoodsReceiptCreate(BaseModel):
    """Payload to record a Goods Receipt Note (GRN)."""

    receipt_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="Optional GRN number; auto-generated if omitted.",
    )
    purchase_order_id: int = Field(..., ge=1)
    idempotency_key: str | None = Field(default=None, min_length=3, max_length=128)
    notes: str | None = None
    items: list[GoodsReceiptItemCreate] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_unique_po_items(self) -> "GoodsReceiptCreate":
        """Ensure each Purchase Order line item appears at most once per receipt."""
        po_item_ids = [item.purchase_order_item_id for item in self.items]
        if len(po_item_ids) != len(set(po_item_ids)):
            raise ValueError("Duplicate purchase_order_item_id entries are not allowed in one receipt")
        return self


class GoodsReceiptItemResponse(BaseModel):
    """Serialized Goods Receipt line item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_item_id: int
    raw_material_id: int
    raw_material_sku: str
    raw_material_name: str
    unit_of_measure: str
    quantity_received: Decimal
    unit_cost: Decimal


class GoodsReceiptResponse(BaseModel):
    """Serialized Goods Receipt Note (GRN) with line items."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    receipt_number: str
    purchase_order_id: int
    po_number: str
    received_by_id: int | None = None
    received_at: datetime
    idempotency_key: str | None = None
    notes: str | None = None
    items: list[GoodsReceiptItemResponse]
    created_at: datetime
    updated_at: datetime
