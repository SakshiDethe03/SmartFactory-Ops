"""Operational Reporting service generating live SQL-backed ERP reports."""

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    InventoryItemType,
    MaintenanceLogStatus,
    MaintenanceType,
    ProductionOrderStatus,
    PurchaseOrderStatus,
    QualityInspectionResult,
)
from app.models.maintenance import Machine, MaintenanceLog
from app.models.product import Product
from app.models.production import ProductionOrder
from app.models.purchase_order import PurchaseOrder
from app.models.quality import QualityInspection
from app.models.raw_material import RawMaterial
from app.models.supplier import Supplier
from app.schemas.reports import (
    InventoryValuationItem,
    InventoryValuationReportResponse,
    MaintenanceHistoryReportResponse,
    MaintenanceHistoryRow,
    ProcurementReportResponse,
    ProductionYieldReportResponse,
    ProductionYieldRow,
    QualitySummaryReportResponse,
    QualitySummaryRow,
    SupplierProcurementRow,
)


def _q4(value: Decimal | int | float | None) -> Decimal:
    return Decimal(value or 0).quantize(Decimal("0.0001"))


def _q2(value: Decimal | int | float | None) -> Decimal:
    return Decimal(value or 0).quantize(Decimal("0.01"))


def get_inventory_valuation_report(
    db: Session,
    *,
    item_type: InventoryItemType | None = None,
    low_stock_only: bool = False,
) -> InventoryValuationReportResponse:
    """Compute per-item and total inventory valuation across raw materials and finished products."""
    items: list[InventoryValuationItem] = []
    total_rm_value = Decimal("0.0000")
    total_fg_value = Decimal("0.0000")

    if item_type in (None, InventoryItemType.RAW_MATERIAL):
        materials = db.scalars(
            select(RawMaterial)
            .where(RawMaterial.is_active.is_(True))
            .order_by(RawMaterial.sku.asc())
        ).all()
        for rm in materials:
            is_low = rm.current_stock <= rm.reorder_level
            if low_stock_only and not is_low:
                continue
            val = _q4(Decimal(rm.current_stock) * Decimal(rm.unit_cost))
            total_rm_value += val
            items.append(
                InventoryValuationItem(
                    item_type=InventoryItemType.RAW_MATERIAL.value,
                    item_id=rm.id,
                    sku=rm.sku,
                    name=rm.name,
                    category=rm.category,
                    unit_of_measure=rm.unit_of_measure,
                    current_stock=_q4(rm.current_stock),
                    threshold_level=_q4(rm.reorder_level),
                    unit_cost=_q4(rm.unit_cost),
                    total_value=val,
                    is_low_stock=is_low,
                )
            )

    if item_type in (None, InventoryItemType.FINISHED_PRODUCT):
        products = db.scalars(
            select(Product)
            .where(Product.is_active.is_(True))
            .order_by(Product.sku.asc())
        ).all()
        for prod in products:
            is_low = prod.current_stock <= prod.minimum_stock_level
            if low_stock_only and not is_low:
                continue
            val = _q4(Decimal(prod.current_stock) * Decimal(prod.standard_cost))
            total_fg_value += val
            items.append(
                InventoryValuationItem(
                    item_type=InventoryItemType.FINISHED_PRODUCT.value,
                    item_id=prod.id,
                    sku=prod.sku,
                    name=prod.name,
                    category=prod.category,
                    unit_of_measure=prod.unit_of_measure,
                    current_stock=_q4(prod.current_stock),
                    threshold_level=_q4(prod.minimum_stock_level),
                    unit_cost=_q4(prod.standard_cost),
                    total_value=val,
                    is_low_stock=is_low,
                )
            )

    return InventoryValuationReportResponse(
        generated_at=datetime.now(UTC),
        total_raw_material_value=_q4(total_rm_value),
        total_finished_goods_value=_q4(total_fg_value),
        grand_total_value=_q4(total_rm_value + total_fg_value),
        items=items,
    )


def get_procurement_report(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    supplier_id: int | None = None,
) -> ProcurementReportResponse:
    """Aggregate purchase order counts and spend per supplier."""
    po_query = select(PurchaseOrder).options(
        selectinload(PurchaseOrder.supplier),
        selectinload(PurchaseOrder.items),
    )
    if start_date is not None:
        po_query = po_query.where(PurchaseOrder.order_date >= start_date)
    if end_date is not None:
        po_query = po_query.where(PurchaseOrder.order_date <= end_date)
    if supplier_id is not None:
        po_query = po_query.where(PurchaseOrder.supplier_id == supplier_id)

    orders = list(db.scalars(po_query).all())
    grouped: dict[int, dict] = {}
    total_spend = Decimal("0.0000")

    for po in orders:
        sup: Supplier = po.supplier
        bucket = grouped.setdefault(
            sup.id,
            {
                "supplier_id": sup.id,
                "supplier_code": sup.code,
                "supplier_name": sup.name,
                "total_orders": 0,
                "draft_orders": 0,
                "approved_or_partial_orders": 0,
                "received_orders": 0,
                "cancelled_orders": 0,
                "total_ordered_value": Decimal("0.0000"),
                "total_received_value": Decimal("0.0000"),
            },
        )
        bucket["total_orders"] += 1
        if po.status == PurchaseOrderStatus.DRAFT.value:
            bucket["draft_orders"] += 1
        elif po.status in (
            PurchaseOrderStatus.APPROVED.value,
            PurchaseOrderStatus.PARTIALLY_RECEIVED.value,
        ):
            bucket["approved_or_partial_orders"] += 1
        elif po.status == PurchaseOrderStatus.RECEIVED.value:
            bucket["received_orders"] += 1
        elif po.status == PurchaseOrderStatus.CANCELLED.value:
            bucket["cancelled_orders"] += 1

        if po.status != PurchaseOrderStatus.CANCELLED.value:
            bucket["total_ordered_value"] += Decimal(po.total_amount)
            total_spend += Decimal(po.total_amount)
            for item in po.items:
                bucket["total_received_value"] += (
                    Decimal(item.quantity_received) * Decimal(item.unit_price)
                )

    rows = [
        SupplierProcurementRow(
            supplier_id=data["supplier_id"],
            supplier_code=data["supplier_code"],
            supplier_name=data["supplier_name"],
            total_orders=data["total_orders"],
            draft_orders=data["draft_orders"],
            approved_or_partial_orders=data["approved_or_partial_orders"],
            received_orders=data["received_orders"],
            cancelled_orders=data["cancelled_orders"],
            total_ordered_value=_q4(data["total_ordered_value"]),
            total_received_value=_q4(data["total_received_value"]),
        )
        for data in sorted(grouped.values(), key=lambda r: r["supplier_code"])
    ]

    return ProcurementReportResponse(
        generated_at=datetime.now(UTC),
        start_date=start_date,
        end_date=end_date,
        total_spend=_q4(total_spend),
        suppliers=rows,
    )


def get_production_yield_report(
    db: Session,
    *,
    product_id: int | None = None,
) -> ProductionYieldReportResponse:
    """Aggregate planned vs produced vs QC pass/fail/scrap quantities per product."""
    query = select(ProductionOrder).options(selectinload(ProductionOrder.product)).where(
        ProductionOrder.status != ProductionOrderStatus.CANCELLED.value
    )
    if product_id is not None:
        query = query.where(ProductionOrder.product_id == product_id)

    orders = list(db.scalars(query).all())
    grouped: dict[int, dict] = {}
    for wo in orders:
        prod = wo.product
        bucket = grouped.setdefault(
            prod.id,
            {
                "product_id": prod.id,
                "product_sku": prod.sku,
                "product_name": prod.name,
                "total_orders": 0,
                "completed_orders": 0,
                "quantity_planned": Decimal("0.0000"),
                "quantity_produced": Decimal("0.0000"),
                "quantity_passed": Decimal("0.0000"),
                "quantity_failed": Decimal("0.0000"),
                "quantity_scrapped": Decimal("0.0000"),
            },
        )
        bucket["total_orders"] += 1
        if wo.status == ProductionOrderStatus.COMPLETED.value:
            bucket["completed_orders"] += 1
        bucket["quantity_planned"] += Decimal(wo.quantity_planned)
        bucket["quantity_produced"] += Decimal(wo.quantity_produced)
        bucket["quantity_passed"] += Decimal(wo.quantity_passed)
        bucket["quantity_failed"] += Decimal(wo.quantity_failed)
        bucket["quantity_scrapped"] += Decimal(wo.quantity_scrapped)

    rows: list[ProductionYieldRow] = []
    for data in sorted(grouped.values(), key=lambda r: r["product_sku"]):
        inspected = data["quantity_passed"] + data["quantity_failed"] + data["quantity_scrapped"]
        pass_pct = (
            round(float((data["quantity_passed"] / inspected) * 100), 2)
            if inspected > Decimal("0")
            else 0.0
        )
        rows.append(
            ProductionYieldRow(
                product_id=data["product_id"],
                product_sku=data["product_sku"],
                product_name=data["product_name"],
                total_orders=data["total_orders"],
                completed_orders=data["completed_orders"],
                quantity_planned=_q4(data["quantity_planned"]),
                quantity_produced=_q4(data["quantity_produced"]),
                quantity_passed=_q4(data["quantity_passed"]),
                quantity_failed=_q4(data["quantity_failed"]),
                quantity_scrapped=_q4(data["quantity_scrapped"]),
                pass_rate_pct=pass_pct,
            )
        )

    return ProductionYieldReportResponse(generated_at=datetime.now(UTC), rows=rows)


def get_quality_summary_report(
    db: Session,
    *,
    product_id: int | None = None,
) -> QualitySummaryReportResponse:
    """Aggregate quality inspection counts, pass rates, and defect quantities per product."""
    query = select(QualityInspection).options(selectinload(QualityInspection.product))
    if product_id is not None:
        query = query.where(QualityInspection.product_id == product_id)

    inspections = list(db.scalars(query).all())
    grouped: dict[int, dict] = {}
    total_inspected = Decimal("0.0000")
    total_passed = Decimal("0.0000")

    for qc in inspections:
        prod = qc.product
        bucket = grouped.setdefault(
            prod.id,
            {
                "product_id": prod.id,
                "product_sku": prod.sku,
                "product_name": prod.name,
                "inspection_count": 0,
                "passed_inspections": 0,
                "partial_pass_inspections": 0,
                "failed_inspections": 0,
                "quantity_inspected": Decimal("0.0000"),
                "quantity_passed": Decimal("0.0000"),
                "quantity_failed": Decimal("0.0000"),
                "quantity_scrapped": Decimal("0.0000"),
            },
        )
        bucket["inspection_count"] += 1
        if qc.result == QualityInspectionResult.PASSED.value:
            bucket["passed_inspections"] += 1
        elif qc.result == QualityInspectionResult.PARTIAL_PASS.value:
            bucket["partial_pass_inspections"] += 1
        else:
            bucket["failed_inspections"] += 1

        bucket["quantity_inspected"] += Decimal(qc.quantity_inspected)
        bucket["quantity_passed"] += Decimal(qc.quantity_passed)
        bucket["quantity_failed"] += Decimal(qc.quantity_failed)
        bucket["quantity_scrapped"] += Decimal(qc.quantity_scrapped)
        total_inspected += Decimal(qc.quantity_inspected)
        total_passed += Decimal(qc.quantity_passed)

    rows: list[QualitySummaryRow] = []
    for data in sorted(grouped.values(), key=lambda r: r["product_sku"]):
        pct = (
            round(float((data["quantity_passed"] / data["quantity_inspected"]) * 100), 2)
            if data["quantity_inspected"] > Decimal("0")
            else 0.0
        )
        rows.append(
            QualitySummaryRow(
                product_id=data["product_id"],
                product_sku=data["product_sku"],
                product_name=data["product_name"],
                inspection_count=data["inspection_count"],
                passed_inspections=data["passed_inspections"],
                partial_pass_inspections=data["partial_pass_inspections"],
                failed_inspections=data["failed_inspections"],
                quantity_inspected=_q4(data["quantity_inspected"]),
                quantity_passed=_q4(data["quantity_passed"]),
                quantity_failed=_q4(data["quantity_failed"]),
                quantity_scrapped=_q4(data["quantity_scrapped"]),
                pass_rate_pct=pct,
            )
        )

    overall_pct = (
        round(float((total_passed / total_inspected) * 100), 2)
        if total_inspected > Decimal("0")
        else 0.0
    )

    return QualitySummaryReportResponse(
        generated_at=datetime.now(UTC),
        total_inspections=len(inspections),
        overall_pass_rate_pct=overall_pct,
        rows=rows,
    )


def get_maintenance_history_report(
    db: Session,
    *,
    machine_id: int | None = None,
) -> MaintenanceHistoryReportResponse:
    """Aggregate maintenance counts, breakdowns, downtime hours, and costs per machine."""
    query = (
        select(Machine)
        .options(selectinload(Machine.maintenance_logs))
        .order_by(Machine.machine_code.asc())
    )
    if machine_id is not None:
        query = query.where(Machine.id == machine_id)

    machines = list(db.scalars(query).all())
    rows: list[MaintenanceHistoryRow] = []
    grand_downtime = Decimal("0.00")
    grand_cost = Decimal("0.00")

    for machine in machines:
        logs: list[MaintenanceLog] = machine.maintenance_logs
        completed_logs = [
            log for log in logs if log.status == MaintenanceLogStatus.COMPLETED.value
        ]
        breakdown_count = sum(
            1 for log in logs if log.maintenance_type == MaintenanceType.BREAKDOWN.value
        )
        downtime = _q2(sum((Decimal(log.downtime_hours) for log in completed_logs), Decimal("0.00")))
        cost = _q2(sum((Decimal(log.cost) for log in completed_logs), Decimal("0.00")))
        grand_downtime += downtime
        grand_cost += cost

        rows.append(
            MaintenanceHistoryRow(
                machine_id=machine.id,
                machine_code=machine.machine_code,
                machine_name=machine.name,
                machine_type=machine.machine_type,
                current_status=machine.status,
                total_logs=len(logs),
                completed_logs=len(completed_logs),
                breakdown_logs=breakdown_count,
                total_downtime_hours=downtime,
                total_cost=cost,
                last_maintenance_date=machine.last_maintenance_date,
                next_maintenance_date=machine.next_maintenance_date,
            )
        )

    return MaintenanceHistoryReportResponse(
        generated_at=datetime.now(UTC),
        total_downtime_hours=_q2(grand_downtime),
        total_maintenance_cost=_q2(grand_cost),
        rows=rows,
    )
