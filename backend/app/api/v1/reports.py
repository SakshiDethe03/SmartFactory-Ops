"""Operational Reports API routes."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.constants import InventoryItemType, RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.schemas.reports import (
    InventoryValuationReportResponse,
    MaintenanceHistoryReportResponse,
    ProcurementReportResponse,
    ProductionYieldReportResponse,
    QualitySummaryReportResponse,
)
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get(
    "/inventory-valuation",
    response_model=InventoryValuationReportResponse,
    summary="Inventory valuation and low-stock report",
    responses={403: {"model": ErrorResponse}},
)
def inventory_valuation_report(
    item_type: InventoryItemType | None = Query(default=None),
    low_stock_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    _: User = Depends(
        require_roles(
            RoleName.ADMIN,
            RoleName.INVENTORY_MANAGER,
            RoleName.PRODUCTION_MANAGER,
        )
    ),
) -> InventoryValuationReportResponse:
    """Return live valuation for active raw materials and finished products."""
    return report_service.get_inventory_valuation_report(
        db,
        item_type=item_type,
        low_stock_only=low_stock_only,
    )


@router.get(
    "/procurement",
    response_model=ProcurementReportResponse,
    summary="Supplier-wise procurement and spend report",
    responses={403: {"model": ErrorResponse}},
)
def procurement_report(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    supplier_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.ADMIN, RoleName.INVENTORY_MANAGER)),
) -> ProcurementReportResponse:
    """Return supplier purchase order counts, ordered value, and received value."""
    return report_service.get_procurement_report(
        db,
        start_date=start_date,
        end_date=end_date,
        supplier_id=supplier_id,
    )


@router.get(
    "/production-yield",
    response_model=ProductionYieldReportResponse,
    summary="Production output and yield report by product",
    responses={403: {"model": ErrorResponse}},
)
def production_yield_report(
    product_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _: User = Depends(
        require_roles(
            RoleName.ADMIN,
            RoleName.PRODUCTION_MANAGER,
            RoleName.QUALITY_INSPECTOR,
        )
    ),
) -> ProductionYieldReportResponse:
    """Return per-product production volume, completions, and quality pass rate."""
    return report_service.get_production_yield_report(db, product_id=product_id)


@router.get(
    "/quality-summary",
    response_model=QualitySummaryReportResponse,
    summary="Quality inspection and defect summary report",
    responses={403: {"model": ErrorResponse}},
)
def quality_summary_report(
    product_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _: User = Depends(
        require_roles(
            RoleName.ADMIN,
            RoleName.QUALITY_INSPECTOR,
            RoleName.PRODUCTION_MANAGER,
        )
    ),
) -> QualitySummaryReportResponse:
    """Return per-product quality inspection outcomes and defect/scrap totals."""
    return report_service.get_quality_summary_report(db, product_id=product_id)


@router.get(
    "/maintenance-history",
    response_model=MaintenanceHistoryReportResponse,
    summary="Machine maintenance history, downtime, and cost report",
    responses={403: {"model": ErrorResponse}},
)
def maintenance_history_report(
    machine_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _: User = Depends(
        require_roles(
            RoleName.ADMIN,
            RoleName.MAINTENANCE_MANAGER,
            RoleName.PRODUCTION_MANAGER,
        )
    ),
) -> MaintenanceHistoryReportResponse:
    """Return per-machine maintenance logs, breakdowns, downtime hours, and costs."""
    return report_service.get_maintenance_history_report(db, machine_id=machine_id)
