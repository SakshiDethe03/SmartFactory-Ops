"""Live database-computed Dashboard Analytics service (zero hardcoded metrics)."""

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import (
    MachineStatus,
    MaintenanceLogStatus,
    ProductionOrderStatus,
    PurchaseOrderStatus,
)
from app.models.maintenance import Machine, MaintenanceLog
from app.models.product import Product
from app.models.production import ProductionOrder
from app.models.purchase_order import PurchaseOrder
from app.models.raw_material import RawMaterial
from app.models.supplier import Supplier
from app.schemas.dashboard import (
    DashboardSummaryResponse,
    InventoryDashboardMetrics,
    MaintenanceDashboardMetrics,
    ProcurementDashboardMetrics,
    ProductionQualityDashboardMetrics,
)


def _q4(value: Decimal | int | float | None) -> Decimal:
    return Decimal(value or 0).quantize(Decimal("0.0001"))


def _q2(value: Decimal | int | float | None) -> Decimal:
    return Decimal(value or 0).quantize(Decimal("0.01"))


def get_dashboard_summary(db: Session) -> DashboardSummaryResponse:
    """Aggregate real-time KPIs across inventory, procurement, production, QC, and maintenance."""
    today = date.today()

    # 1. Inventory metrics
    total_rm = int(
        db.scalar(select(func.count(RawMaterial.id)).where(RawMaterial.is_active.is_(True))) or 0
    )
    low_rm = int(
        db.scalar(
            select(func.count(RawMaterial.id)).where(
                RawMaterial.is_active.is_(True),
                RawMaterial.current_stock <= RawMaterial.reorder_level,
            )
        )
        or 0
    )
    rm_value = _q4(
        db.scalar(
            select(func.coalesce(func.sum(RawMaterial.current_stock * RawMaterial.unit_cost), 0)).where(
                RawMaterial.is_active.is_(True)
            )
        )
    )

    total_prod = int(
        db.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))) or 0
    )
    low_prod = int(
        db.scalar(
            select(func.count(Product.id)).where(
                Product.is_active.is_(True),
                Product.current_stock <= Product.minimum_stock_level,
            )
        )
        or 0
    )
    prod_value = _q4(
        db.scalar(
            select(func.coalesce(func.sum(Product.current_stock * Product.standard_cost), 0)).where(
                Product.is_active.is_(True)
            )
        )
    )

    # 2. Procurement metrics
    active_suppliers = int(
        db.scalar(select(func.count(Supplier.id)).where(Supplier.is_active.is_(True))) or 0
    )
    po_status_counts = {s.value: 0 for s in PurchaseOrderStatus}
    for row_status, cnt in db.execute(
        select(PurchaseOrder.status, func.count(PurchaseOrder.id)).group_by(PurchaseOrder.status)
    ).all():
        po_status_counts[row_status] = int(cnt)

    open_po_statuses = (
        PurchaseOrderStatus.DRAFT.value,
        PurchaseOrderStatus.APPROVED.value,
        PurchaseOrderStatus.PARTIALLY_RECEIVED.value,
    )
    open_po_count = sum(po_status_counts[s] for s in open_po_statuses)
    open_po_value = _q4(
        db.scalar(
            select(func.coalesce(func.sum(PurchaseOrder.total_amount), 0)).where(
                PurchaseOrder.status.in_(
                    (
                        PurchaseOrderStatus.APPROVED.value,
                        PurchaseOrderStatus.PARTIALLY_RECEIVED.value,
                    )
                )
            )
        )
    )

    # 3. Production & Quality metrics
    wo_status_counts = {s.value: 0 for s in ProductionOrderStatus}
    for row_status, cnt in db.execute(
        select(ProductionOrder.status, func.count(ProductionOrder.id)).group_by(
            ProductionOrder.status
        )
    ).all():
        wo_status_counts[row_status] = int(cnt)

    totals_row = db.execute(
        select(
            func.coalesce(func.sum(ProductionOrder.quantity_planned), 0),
            func.coalesce(func.sum(ProductionOrder.quantity_produced), 0),
            func.coalesce(func.sum(ProductionOrder.quantity_passed), 0),
            func.coalesce(func.sum(ProductionOrder.quantity_failed), 0),
            func.coalesce(func.sum(ProductionOrder.quantity_scrapped), 0),
        ).where(ProductionOrder.status != ProductionOrderStatus.CANCELLED.value)
    ).one()

    qty_planned = _q4(totals_row[0])
    qty_produced = _q4(totals_row[1])
    qty_passed = _q4(totals_row[2])
    qty_failed = _q4(totals_row[3])
    qty_scrapped = _q4(totals_row[4])
    qty_inspected = _q4(qty_passed + qty_failed + qty_scrapped)

    quality_pass_rate = (
        round(float((qty_passed / qty_inspected) * 100), 2)
        if qty_inspected > Decimal("0")
        else 0.0
    )
    production_yield = (
        round(float((qty_produced / qty_planned) * 100), 2)
        if qty_planned > Decimal("0")
        else 0.0
    )

    # 4. Maintenance metrics
    active_machines = int(
        db.scalar(select(func.count(Machine.id)).where(Machine.is_active.is_(True))) or 0
    )
    machine_status_counts = {s.value: 0 for s in MachineStatus}
    for row_status, cnt in db.execute(
        select(Machine.status, func.count(Machine.id))
        .where(Machine.is_active.is_(True))
        .group_by(Machine.status)
    ).all():
        machine_status_counts[row_status] = int(cnt)

    open_maint_logs = int(
        db.scalar(
            select(func.count(MaintenanceLog.id)).where(
                MaintenanceLog.status.in_(
                    (
                        MaintenanceLogStatus.SCHEDULED.value,
                        MaintenanceLogStatus.IN_PROGRESS.value,
                    )
                )
            )
        )
        or 0
    )
    overdue_logs = int(
        db.scalar(
            select(func.count(MaintenanceLog.id)).where(
                MaintenanceLog.status == MaintenanceLogStatus.SCHEDULED.value,
                MaintenanceLog.scheduled_date.is_not(None),
                MaintenanceLog.scheduled_date < today,
            )
        )
        or 0
    )
    maint_totals = db.execute(
        select(
            func.coalesce(func.sum(MaintenanceLog.downtime_hours), 0),
            func.coalesce(func.sum(MaintenanceLog.cost), 0),
        ).where(MaintenanceLog.status == MaintenanceLogStatus.COMPLETED.value)
    ).one()

    return DashboardSummaryResponse(
        generated_at=datetime.now(UTC),
        inventory=InventoryDashboardMetrics(
            total_raw_materials=total_rm,
            low_stock_raw_materials=low_rm,
            raw_material_inventory_value=rm_value,
            total_products=total_prod,
            low_stock_products=low_prod,
            finished_goods_inventory_value=prod_value,
        ),
        procurement=ProcurementDashboardMetrics(
            total_active_suppliers=active_suppliers,
            purchase_orders_by_status=po_status_counts,
            open_purchase_orders_count=open_po_count,
            open_purchase_orders_value=open_po_value,
        ),
        production_quality=ProductionQualityDashboardMetrics(
            production_orders_by_status=wo_status_counts,
            total_units_planned=qty_planned,
            total_units_produced=qty_produced,
            total_units_inspected=qty_inspected,
            total_units_passed=qty_passed,
            total_units_failed=qty_failed,
            total_units_scrapped=qty_scrapped,
            quality_pass_rate_pct=quality_pass_rate,
            production_yield_pct=production_yield,
        ),
        maintenance=MaintenanceDashboardMetrics(
            total_active_machines=active_machines,
            machines_by_status=machine_status_counts,
            open_maintenance_logs=open_maint_logs,
            overdue_maintenance_count=overdue_logs,
            total_downtime_hours=_q2(maint_totals[0]),
            total_maintenance_cost=_q2(maint_totals[1]),
        ),
    )
