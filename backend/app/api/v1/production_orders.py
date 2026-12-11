"""Production Order and Material Consumption API routes."""

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import ProductionOrderStatus, RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.production import (
    ConsumeMaterialsRequest,
    ProductionCompleteRequest,
    ProductionOrderCreate,
    ProductionOrderResponse,
)
from app.services import production_service

router = APIRouter(prefix="/production-orders", tags=["Production & Material Consumption"])

PROD_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.PRODUCTION_MANAGER,
    RoleName.INVENTORY_MANAGER,
    RoleName.QUALITY_INSPECTOR,
)
PROD_WRITE_ROLES = (RoleName.ADMIN, RoleName.PRODUCTION_MANAGER)


@router.get(
    "",
    response_model=PaginatedResponse[ProductionOrderResponse],
    summary="List production orders with pagination and filtering",
)
def list_production_orders(
    pagination: PaginationParams = Depends(get_pagination_params),
    status_filter: ProductionOrderStatus | None = Query(default=None, alias="status"),
    product_id: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PROD_READ_ROLES)),
) -> PaginatedResponse[ProductionOrderResponse]:
    """Return a paginated, filtered list of production orders."""
    items, total, total_pages = production_service.list_production_orders(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        status=status_filter,
        product_id=product_id,
        search=search,
    )
    return PaginatedResponse[ProductionOrderResponse](
        items=[production_service.serialize_production_order(po) for po in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=ProductionOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a production order in PLANNED status",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def create_production_order(
    payload: ProductionOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*PROD_WRITE_ROLES)),
) -> ProductionOrderResponse:
    """Create a production order linked to a product and active BOM."""
    order = production_service.create_production_order(db, payload, current_user.id)
    return production_service.serialize_production_order(order)


@router.get(
    "/{order_id}",
    response_model=ProductionOrderResponse,
    summary="Get production order details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_production_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PROD_READ_ROLES)),
) -> ProductionOrderResponse:
    """Retrieve a single production order with BOM and material consumption history."""
    order = production_service.get_production_order_by_id(db, order_id)
    return production_service.serialize_production_order(order)


@router.post(
    "/{order_id}/start",
    response_model=ProductionOrderResponse,
    summary="Start a PLANNED production order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def start_production_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PROD_WRITE_ROLES)),
) -> ProductionOrderResponse:
    """Transition a PLANNED production order to IN_PROGRESS."""
    order = production_service.start_production_order(db, order_id)
    return production_service.serialize_production_order(order)


@router.post(
    "/{order_id}/consume-materials",
    response_model=ProductionOrderResponse,
    summary="Consume raw materials for an IN_PROGRESS production order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate material deduction prevented"},
        422: {"model": ErrorResponse, "description": "Insufficient raw material stock"},
    },
)
def consume_materials(
    order_id: int,
    payload: ConsumeMaterialsRequest = Body(default_factory=ConsumeMaterialsRequest),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*PROD_WRITE_ROLES)),
) -> ProductionOrderResponse:
    """Atomically deduct BOM or specified raw materials from inventory and log ledger entries."""
    order = production_service.consume_materials(
        db=db,
        order_id=order_id,
        payload=payload,
        consumed_by_id=current_user.id,
    )
    return production_service.serialize_production_order(order)


@router.post(
    "/{order_id}/complete",
    response_model=ProductionOrderResponse,
    summary="Complete an IN_PROGRESS production order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def complete_production_order(
    order_id: int,
    payload: ProductionCompleteRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PROD_WRITE_ROLES)),
) -> ProductionOrderResponse:
    """Mark a production order as COMPLETED with produced quantity ready for QC inspection."""
    order = production_service.complete_production_order(db, order_id, payload)
    return production_service.serialize_production_order(order)


@router.post(
    "/{order_id}/cancel",
    response_model=ProductionOrderResponse,
    summary="Cancel a PLANNED production order",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def cancel_production_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*PROD_WRITE_ROLES)),
) -> ProductionOrderResponse:
    """Cancel a PLANNED production order before material consumption."""
    order = production_service.cancel_production_order(db, order_id)
    return production_service.serialize_production_order(order)
