"""Pydantic schemas for Supplier management."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SupplierBase(BaseModel):
    """Shared supplier attributes."""

    code: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    name: str = Field(..., min_length=2, max_length=150)
    contact_person: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = None
    payment_terms: str | None = Field(default=None, max_length=100)
    lead_time_days: int = Field(default=0, ge=0)


class SupplierCreate(SupplierBase):
    """Payload to create a supplier."""

    is_active: bool = True


class SupplierUpdate(BaseModel):
    """Payload to update an existing supplier."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    contact_person: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = None
    payment_terms: str | None = Field(default=None, max_length=100)
    lead_time_days: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class SupplierResponse(SupplierBase):
    """Serialized supplier response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
