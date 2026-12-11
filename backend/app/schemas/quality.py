"""Pydantic schemas for Quality Control Inspections."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.constants import QualityInspectionResult


class QualityInspectionCreate(BaseModel):
    """Payload to record a Quality Inspection for a completed Production Order."""

    inspection_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="Optional QC number; auto-generated if omitted.",
    )
    production_order_id: int = Field(..., ge=1)
    quantity_inspected: Decimal = Field(..., gt=0)
    quantity_passed: Decimal = Field(..., ge=0)
    quantity_failed: Decimal = Field(default=Decimal("0.0000"), ge=0)
    quantity_scrapped: Decimal = Field(default=Decimal("0.0000"), ge=0)
    defect_notes: str | None = None
    idempotency_key: str | None = Field(default=None, min_length=3, max_length=128)

    @model_validator(mode="after")
    def validate_quantity_breakdown(self) -> "QualityInspectionCreate":
        """Ensure passed + failed + scrapped equals total inspected quantity."""
        total = self.quantity_passed + self.quantity_failed + self.quantity_scrapped
        if total != self.quantity_inspected:
            raise ValueError(
                f"quantity_passed ({self.quantity_passed}) + quantity_failed ({self.quantity_failed}) "
                f"+ quantity_scrapped ({self.quantity_scrapped}) must equal quantity_inspected ({self.quantity_inspected})"
            )
        return self


class QualityInspectionResponse(BaseModel):
    """Serialized Quality Inspection record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    inspection_number: str
    production_order_id: int
    production_order_number: str
    product_id: int
    product_sku: str
    product_name: str
    inspector_id: int | None = None
    quantity_inspected: Decimal
    quantity_passed: Decimal
    quantity_failed: Decimal
    quantity_scrapped: Decimal
    result: QualityInspectionResult
    defect_notes: str | None = None
    idempotency_key: str | None = None
    inspected_at: datetime
    created_at: datetime
    updated_at: datetime
