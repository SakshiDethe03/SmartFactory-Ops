"""Goods Receipt API routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.goods_receipt import GoodsReceiptCreate, GoodsReceiptResponse
from app.services import goods_receipt_service

router = APIRouter(prefix="/goods-receipts", tags=["Goods Receipts"])

GRN_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.INVENTORY_MANAGER,
    RoleName.QUALITY_INSPECTOR,
)
GRN_WRITE_ROLES = (RoleName.ADMIN, RoleName.INVENTORY_MANAGER)


@router.get(
    "",
    response_model=PaginatedResponse[GoodsReceiptResponse],
    summary="List goods receipts with pagination and filtering",
)
def list_goods_receipts(
    pagination: PaginationParams = Depends(get_pagination_params),
    purchase_order_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*GRN_READ_ROLES)),
) -> PaginatedResponse[GoodsReceiptResponse]:
    """Return a paginated list of Goods Receipt Notes (GRNs)."""
    items, total, total_pages = goods_receipt_service.list_goods_receipts(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        purchase_order_id=purchase_order_id,
    )
    return PaginatedResponse[GoodsReceiptResponse](
        items=[goods_receipt_service.serialize_goods_receipt(grn) for grn in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=GoodsReceiptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Receive goods against an approved Purchase Order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate receipt or idempotency_key"},
        422: {"model": ErrorResponse, "description": "PO status or over-receipt violation"},
    },
)
def create_goods_receipt(
    payload: GoodsReceiptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRN_WRITE_ROLES)),
) -> GoodsReceiptResponse:
    """Record physical receipt of raw materials, update PO status, and increment stock."""
    grn = goods_receipt_service.create_goods_receipt(db, payload, current_user.id)
    return goods_receipt_service.serialize_goods_receipt(grn)


@router.get(
    "/{grn_id}",
    response_model=GoodsReceiptResponse,
    summary="Get goods receipt details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_goods_receipt(
    grn_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*GRN_READ_ROLES)),
) -> GoodsReceiptResponse:
    """Retrieve a single Goods Receipt Note by id."""
    grn = goods_receipt_service.get_goods_receipt_by_id(db, grn_id)
    return goods_receipt_service.serialize_goods_receipt(grn)
