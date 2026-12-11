"""Pydantic schemas for RawMaterial, Product, Stock Adjustments, and InventoryTransactions."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import InventoryItemType, InventoryTransactionType


class AdjustmentDirection(StrEnum):
    """Direction of a manual inventory stock adjustment."""

    IN = "IN"
    OUT = "OUT"


class RawMaterialBase(BaseModel):
    """Shared fields for raw material records."""

    sku: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    name: str = Field(..., min_length=2, max_length=150)
    description: str | None = None
    category: str | None = Field(default=None, max_length=80)
    unit_of_measure: str = Field(default="kg", min_length=1, max_length=32)
    reorder_level: Decimal = Field(default=Decimal("0.0000"), ge=0)
    unit_cost: Decimal = Field(default=Decimal("0.0000"), ge=0)


class RawMaterialCreate(RawMaterialBase):
    """Payload to create a raw material with optional opening stock."""

    initial_stock: Decimal = Field(default=Decimal("0.0000"), ge=0)
    is_active: bool = True


class RawMaterialUpdate(BaseModel):
    """Payload to update raw material metadata and thresholds (stock via ledger only)."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    category: str | None = Field(default=None, max_length=80)
    unit_of_measure: str | None = Field(default=None, min_length=1, max_length=32)
    reorder_level: Decimal | None = Field(default=None, ge=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class RawMaterialResponse(RawMaterialBase):
    """Serialized raw material response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    current_stock: Decimal
    is_low_stock: bool = False
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProductBase(BaseModel):
    """Shared fields for finished product records."""

    sku: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    name: str = Field(..., min_length=2, max_length=150)
    description: str | None = None
    category: str | None = Field(default=None, max_length=80)
    unit_of_measure: str = Field(default="pcs", min_length=1, max_length=32)
    minimum_stock_level: Decimal = Field(default=Decimal("0.0000"), ge=0)
    standard_cost: Decimal = Field(default=Decimal("0.0000"), ge=0)
    selling_price: Decimal = Field(default=Decimal("0.0000"), ge=0)


class ProductCreate(ProductBase):
    """Payload to create a finished product with optional opening stock."""

    initial_stock: Decimal = Field(default=Decimal("0.0000"), ge=0)
    is_active: bool = True


class ProductUpdate(BaseModel):
    """Payload to update finished product metadata and pricing (stock via ledger only)."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    category: str | None = Field(default=None, max_length=80)
    unit_of_measure: str | None = Field(default=None, min_length=1, max_length=32)
    minimum_stock_level: Decimal | None = Field(default=None, ge=0)
    standard_cost: Decimal | None = Field(default=None, ge=0)
    selling_price: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProductResponse(ProductBase):
    """Serialized finished product response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    current_stock: Decimal
    is_low_stock: bool = False
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StockAdjustmentRequest(BaseModel):
    """Controlled manual stock adjustment payload that generates an audit ledger entry."""

    direction: AdjustmentDirection
    quantity: Decimal = Field(..., gt=0)
    notes: str = Field(..., min_length=3, max_length=500)
    idempotency_key: str | None = Field(default=None, min_length=3, max_length=128)


class InventoryTransactionResponse(BaseModel):
    """Serialized inventory transaction audit entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    item_type: InventoryItemType
    raw_material_id: int | None = None
    product_id: int | None = None
    transaction_type: InventoryTransactionType
    quantity: Decimal
    quantity_before: Decimal
    quantity_after: Decimal
    reference_type: str | None = None
    reference_id: int | None = None
    idempotency_key: str | None = None
    notes: str | None = None
    performed_by_id: int | None = None
    created_at: datetime
