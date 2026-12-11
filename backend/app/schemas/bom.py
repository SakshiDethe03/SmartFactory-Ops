"""Pydantic schemas for Bill of Materials (BOM)."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BOMItemCreate(BaseModel):
    """Raw material component entry in a BOM."""

    raw_material_id: int = Field(..., ge=1)
    quantity_per_unit: Decimal = Field(..., gt=0)
    notes: str | None = Field(default=None, max_length=255)


class BOMCreate(BaseModel):
    """Payload to create a Bill of Materials for a finished product."""

    product_id: int = Field(..., ge=1)
    version: str = Field(default="1.0", min_length=1, max_length=32)
    name: str = Field(..., min_length=2, max_length=150)
    is_active: bool = True
    notes: str | None = None
    items: list[BOMItemCreate] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_unique_materials(self) -> "BOMCreate":
        """Ensure each raw material appears at most once in a BOM."""
        material_ids = [item.raw_material_id for item in self.items]
        if len(material_ids) != len(set(material_ids)):
            raise ValueError("Duplicate raw_material_id entries are not allowed in a BOM")
        return self


class BOMUpdate(BaseModel):
    """Payload to update BOM metadata or component recipe."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    is_active: bool | None = None
    notes: str | None = None
    items: list[BOMItemCreate] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_unique_materials(self) -> "BOMUpdate":
        """Ensure replacement BOM items do not duplicate raw materials."""
        if self.items is not None:
            material_ids = [item.raw_material_id for item in self.items]
            if len(material_ids) != len(set(material_ids)):
                raise ValueError("Duplicate raw_material_id entries are not allowed in a BOM")
        return self


class BOMItemResponse(BaseModel):
    """Serialized BOM component line."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    raw_material_id: int
    raw_material_sku: str
    raw_material_name: str
    unit_of_measure: str
    quantity_per_unit: Decimal
    notes: str | None = None


class BOMResponse(BaseModel):
    """Serialized Bill of Materials."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_sku: str
    product_name: str
    version: str
    name: str
    is_active: bool
    notes: str | None = None
    created_by_id: int | None = None
    items: list[BOMItemResponse]
    created_at: datetime
    updated_at: datetime
