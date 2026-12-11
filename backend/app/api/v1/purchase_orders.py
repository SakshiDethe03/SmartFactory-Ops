"""Procurement & Purchase Order API routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import PurchaseOrderStatus, RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderResponse,
    PurchaseOrderUpdate,
)
from app.services import purchase_order_service

router = APIRouter(prefix="/purchase-orders", tags=["Procurement & Purchase Orders"])

PO_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.INVENTORY_MANAGER,
    RoleName.PRODUCTION_MANAGER,
    RoleName.QUALITY_INSPECTOR,
)
PO_WRITE_ROLES = (RoleName.ADMIN, RoleName.INVENTORY_MANAGER)


@router.get(
    "",
    response_model=PaginatedResponse[PurchaseOrderResponse],
    summary="List purchase orders with pagination and filtering",
)
def list_purchase_orders(
    pagination: PaginationParams = Depends(get_pagination_params),
    status_filter: PurchaseOrderStatus | None = Query(default=None, alias="status"),
    supplier_id: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PO_READ_ROLES)),
) -> PaginatedResponse[PurchaseOrderResponse]:
    """Return a paginated, filtered list of purchase orders."""
    items, total, total_pages = purchase_order_service.list_purchase_orders(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        status=status_filter,
        supplier_id=supplier_id,
        search=search,
    )
    return PaginatedResponse[PurchaseOrderResponse](
        items=[purchase_order_service.serialize_purchase_order(po) for po in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a purchase order in DRAFT status",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*PO_WRITE_ROLES)),
) -> PurchaseOrderResponse:
    """Create a new purchase order for raw materials."""
    po = purchase_order_service.create_purchase_order(db, payload, current_user.id)
    return purchase_order_service.serialize_purchase_order(po)


@router.get(
    "/{po_id}",
    response_model=PurchaseOrderResponse,
    summary="Get purchase order details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PO_READ_ROLES)),
) -> PurchaseOrderResponse:
    """Retrieve a single purchase order with supplier and line items."""
    po = purchase_order_service.get_purchase_order_by_id(db, po_id)
    return purchase_order_service.serialize_purchase_order(po)


@router.patch(
    "/{po_id}",
    response_model=PurchaseOrderResponse,
    summary="Update a DRAFT purchase order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def update_purchase_order(
    po_id: int,
    payload: PurchaseOrderUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PO_WRITE_ROLES)),
) -> PurchaseOrderResponse:
    """Update a purchase order while it is still in DRAFT status."""
    po = purchase_order_service.update_purchase_order(db, po_id, payload)
    return purchase_order_service.serialize_purchase_order(po)


@router.post(
    "/{po_id}/approve",
    response_model=PurchaseOrderResponse,
    summary="Approve a DRAFT purchase order for receiving",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def approve_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*PO_WRITE_ROLES)),
) -> PurchaseOrderResponse:
    """Approve a DRAFT purchase order so goods receipts can be recorded against it."""
    po = purchase_order_service.approve_purchase_order(db, po_id, current_user.id)
    return purchase_order_service.serialize_purchase_order(po)


@router.post(
    "/{po_id}/cancel",
    response_model=PurchaseOrderResponse,
    summary="Cancel a DRAFT or APPROVED purchase order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def cancel_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PO_WRITE_ROLES)),
) -> PurchaseOrderResponse:
    """Cancel a purchase order prior to goods receipt."""
    po = purchase_order_service.cancel_purchase_order(db, po_id)
    return purchase_order_service.serialize_purchase_order(po)
