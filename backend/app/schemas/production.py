"""Pydantic schemas for Production Orders and Material Consumption."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.constants import ProductionOrderStatus


class ProductionOrderCreate(BaseModel):
    """Payload to schedule a new Production Order in PLANNED status."""

    order_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="Optional work order number; auto-generated if omitted.",
    )
    product_id: int = Field(..., ge=1)
    bom_id: int = Field(..., ge=1)
    quantity_planned: Decimal = Field(..., gt=0)
    planned_start_date: date | None = None
    planned_end_date: date | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "ProductionOrderCreate":
        """Ensure planned_end_date is not earlier than planned_start_date."""
        if (
            self.planned_start_date is not None
            and self.planned_end_date is not None
            and self.planned_end_date < self.planned_start_date
        ):
            raise ValueError("planned_end_date cannot be earlier than planned_start_date")
        return self


class MaterialConsumptionItemRequest(BaseModel):
    """Optional override entry for consuming a specific raw material quantity."""

    raw_material_id: int = Field(..., ge=1)
    quantity: Decimal = Field(..., gt=0)


class ConsumeMaterialsRequest(BaseModel):
    """Payload to consume raw materials for an in-progress Production Order."""

    items: list[MaterialConsumptionItemRequest] | None = Field(
        default=None,
        min_length=1,
        description="Optional explicit material list; when omitted, consumes full BOM requirements for quantity_planned.",
    )
    idempotency_key: str | None = Field(default=None, min_length=3, max_length=128)
    notes: str | None = None

    @model_validator(mode="after")
    def validate_unique_materials(self) -> "ConsumeMaterialsRequest":
        """Prevent duplicate raw_material_id lines in a single consumption request."""
        if self.items is not None:
            ids = [item.raw_material_id for item in self.items]
            if len(ids) != len(set(ids)):
                raise ValueError("Duplicate raw_material_id entries are not allowed in one request")
        return self


class ProductionCompleteRequest(BaseModel):
    """Payload to mark a Production Order as COMPLETED."""

    quantity_produced: Decimal = Field(..., gt=0)
    notes: str | None = None


class MaterialConsumptionResponse(BaseModel):
    """Serialized material consumption audit record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    production_order_id: int
    raw_material_id: int
    raw_material_sku: str
    raw_material_name: str
    unit_of_measure: str
    quantity_consumed: Decimal
    consumed_by_id: int | None = None
    consumed_at: datetime
    idempotency_key: str | None = None
    notes: str | None = None


class ProductionOrderResponse(BaseModel):
    """Serialized Production Order with BOM/product summary and consumptions."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    product_id: int
    product_sku: str
    product_name: str
    bom_id: int
    bom_version: str
    status: ProductionOrderStatus
    quantity_planned: Decimal
    quantity_produced: Decimal
    quantity_passed: Decimal
    quantity_failed: Decimal
    quantity_scrapped: Decimal
    quantity_pending_qc: Decimal
    bom_consumed: bool
    planned_start_date: date | None = None
    planned_end_date: date | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    notes: str | None = None
    created_by_id: int | None = None
    consumptions: list[MaterialConsumptionResponse]
    created_at: datetime
    updated_at: datetime
