"""Pydantic schemas for Operational Reports."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class InventoryValuationItem(BaseModel):
    """Valuation line for a single raw material or finished product."""

    item_type: str
    item_id: int
    sku: str
    name: str
    category: str | None = None
    unit_of_measure: str
    current_stock: Decimal
    threshold_level: Decimal
    unit_cost: Decimal
    total_value: Decimal
    is_low_stock: bool


class InventoryValuationReportResponse(BaseModel):
    """Inventory valuation report across raw materials and finished products."""

    generated_at: datetime
    total_raw_material_value: Decimal
    total_finished_goods_value: Decimal
    grand_total_value: Decimal
    items: list[InventoryValuationItem]


class SupplierProcurementRow(BaseModel):
    """Supplier-level procurement performance summary."""

    supplier_id: int
    supplier_code: str
    supplier_name: str
    total_orders: int
    draft_orders: int
    approved_or_partial_orders: int
    received_orders: int
    cancelled_orders: int
    total_ordered_value: Decimal
    total_received_value: Decimal


class ProcurementReportResponse(BaseModel):
    """Procurement summary report filtered by date range or supplier."""

    generated_at: datetime
    start_date: date | None = None
    end_date: date | None = None
    total_spend: Decimal
    suppliers: list[SupplierProcurementRow]


class ProductionYieldRow(BaseModel):
    """Per-product manufacturing yield & quality breakdown."""

    product_id: int
    product_sku: str
    product_name: str
    total_orders: int
    completed_orders: int
    quantity_planned: Decimal
    quantity_produced: Decimal
    quantity_passed: Decimal
    quantity_failed: Decimal
    quantity_scrapped: Decimal
    pass_rate_pct: float


class ProductionYieldReportResponse(BaseModel):
    """Production efficiency and yield report."""

    generated_at: datetime
    rows: list[ProductionYieldRow]


class QualitySummaryRow(BaseModel):
    """Product-level quality inspection summary."""

    product_id: int
    product_sku: str
    product_name: str
    inspection_count: int
    passed_inspections: int
    partial_pass_inspections: int
    failed_inspections: int
    quantity_inspected: Decimal
    quantity_passed: Decimal
    quantity_failed: Decimal
    quantity_scrapped: Decimal
    pass_rate_pct: float


class QualitySummaryReportResponse(BaseModel):
    """Quality control inspection summary report."""

    generated_at: datetime
    total_inspections: int
    overall_pass_rate_pct: float
    rows: list[QualitySummaryRow]


class MaintenanceHistoryRow(BaseModel):
    """Machine-level maintenance history and downtime aggregation."""

    machine_id: int
    machine_code: str
    machine_name: str
    machine_type: str
    current_status: str
    total_logs: int
    completed_logs: int
    breakdown_logs: int
    total_downtime_hours: Decimal
    total_cost: Decimal
    last_maintenance_date: date | None = None
    next_maintenance_date: date | None = None


class MaintenanceHistoryReportResponse(BaseModel):
    """Machine maintenance history & cost report."""

    generated_at: datetime
    total_downtime_hours: Decimal
    total_maintenance_cost: Decimal
    rows: list[MaintenanceHistoryRow]
