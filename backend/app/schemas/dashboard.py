"""Pydantic schemas for live database-driven Dashboard Analytics."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class InventoryDashboardMetrics(BaseModel):
    """Aggregated raw material and finished goods inventory metrics."""

    total_raw_materials: int
    low_stock_raw_materials: int
    raw_material_inventory_value: Decimal
    total_products: int
    low_stock_products: int
    finished_goods_inventory_value: Decimal


class ProcurementDashboardMetrics(BaseModel):
    """Aggregated supplier and purchase order metrics."""

    total_active_suppliers: int
    purchase_orders_by_status: dict[str, int]
    open_purchase_orders_count: int
    open_purchase_orders_value: Decimal


class ProductionQualityDashboardMetrics(BaseModel):
    """Aggregated manufacturing output and quality inspection metrics."""

    production_orders_by_status: dict[str, int]
    total_units_planned: Decimal
    total_units_produced: Decimal
    total_units_inspected: Decimal
    total_units_passed: Decimal
    total_units_failed: Decimal
    total_units_scrapped: Decimal
    quality_pass_rate_pct: float
    production_yield_pct: float


class MaintenanceDashboardMetrics(BaseModel):
    """Aggregated equipment health and maintenance metrics."""

    total_active_machines: int
    machines_by_status: dict[str, int]
    open_maintenance_logs: int
    overdue_maintenance_count: int
    total_downtime_hours: Decimal
    total_maintenance_cost: Decimal


class DashboardSummaryResponse(BaseModel):
    """Top-level live KPI summary for the SmartFactory ERP executive dashboard."""

    generated_at: datetime
    inventory: InventoryDashboardMetrics
    procurement: ProcurementDashboardMetrics
    production_quality: ProductionQualityDashboardMetrics
    maintenance: MaintenanceDashboardMetrics
