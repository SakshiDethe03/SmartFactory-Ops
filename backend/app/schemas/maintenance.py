"""Pydantic schemas for Machine Registry and Maintenance Logs."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import (
    MachineStatus,
    MaintenanceLogStatus,
    MaintenancePriority,
    MaintenanceType,
)


class MachineCreate(BaseModel):
    """Payload to register a factory machine."""

    machine_code: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    name: str = Field(..., min_length=2, max_length=150)
    machine_type: str = Field(..., min_length=2, max_length=80)
    location: str | None = Field(default=None, max_length=120)
    manufacturer: str | None = Field(default=None, max_length=120)
    model_number: str | None = Field(default=None, max_length=80)
    serial_number: str | None = Field(default=None, max_length=80)
    status: MachineStatus = MachineStatus.OPERATIONAL
    purchase_date: date | None = None
    last_maintenance_date: date | None = None
    next_maintenance_date: date | None = None
    is_active: bool = True
    notes: str | None = None


class MachineUpdate(BaseModel):
    """Payload to update machine metadata, schedule, or operational status."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    machine_type: str | None = Field(default=None, min_length=2, max_length=80)
    location: str | None = Field(default=None, max_length=120)
    manufacturer: str | None = Field(default=None, max_length=120)
    model_number: str | None = Field(default=None, max_length=80)
    status: MachineStatus | None = None
    next_maintenance_date: date | None = None
    is_active: bool | None = None
    notes: str | None = None


class MachineResponse(BaseModel):
    """Serialized machine record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    machine_code: str
    name: str
    machine_type: str
    location: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    status: MachineStatus
    purchase_date: date | None = None
    last_maintenance_date: date | None = None
    next_maintenance_date: date | None = None
    is_active: bool
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class MaintenanceLogCreate(BaseModel):
    """Payload to schedule or report a machine maintenance task."""

    log_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="Optional maintenance log number; auto-generated if omitted.",
    )
    machine_id: int = Field(..., ge=1)
    maintenance_type: MaintenanceType
    priority: MaintenancePriority = MaintenancePriority.MEDIUM
    title: str = Field(..., min_length=3, max_length=150)
    description: str | None = None
    scheduled_date: date | None = None


class MaintenanceLogCompleteRequest(BaseModel):
    """Payload to complete an IN_PROGRESS maintenance log."""

    downtime_hours: Decimal = Field(default=Decimal("0.00"), ge=0)
    cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    resolution_notes: str = Field(..., min_length=3, max_length=1000)
    next_maintenance_date: date | None = None
    machine_status_after: MachineStatus = MachineStatus.OPERATIONAL


class MaintenanceLogResponse(BaseModel):
    """Serialized maintenance log with machine summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    log_number: str
    machine_id: int
    machine_code: str
    machine_name: str
    maintenance_type: MaintenanceType
    priority: MaintenancePriority
    status: MaintenanceLogStatus
    title: str
    description: str | None = None
    scheduled_date: date | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    downtime_hours: Decimal
    cost: Decimal
    performed_by_id: int | None = None
    resolution_notes: str | None = None
    created_at: datetime
    updated_at: datetime
