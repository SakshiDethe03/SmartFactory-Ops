"""Inventory management API routes (raw materials, finished products, and ledger)."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    PaginationParams,
    get_current_user,
    get_pagination_params,
    require_roles,
)
from app.core.constants import InventoryItemType, InventoryTransactionType, RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.inventory import (
    InventoryTransactionResponse,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    RawMaterialCreate,
    RawMaterialResponse,
    RawMaterialUpdate,
    StockAdjustmentRequest,
)
from app.services import inventory_service

router = APIRouter(prefix="/inventory", tags=["Inventory"])

INVENTORY_WRITE_ROLES = (RoleName.ADMIN, RoleName.INVENTORY_MANAGER)
LEDGER_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.INVENTORY_MANAGER,
    RoleName.PRODUCTION_MANAGER,
    RoleName.QUALITY_INSPECTOR,
)


# --- Raw Materials ---


@router.get(
    "/raw-materials",
    response_model=PaginatedResponse[RawMaterialResponse],
    summary="List raw materials with pagination and filtering",
)
def list_raw_materials(
    pagination: PaginationParams = Depends(get_pagination_params),
    category: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    low_stock_only: bool = Query(default=False, description="Only return items at or below reorder_level"),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PaginatedResponse[RawMaterialResponse]:
    """Return a paginated list of raw materials."""
    items, total, total_pages = inventory_service.list_raw_materials(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        category=category,
        is_active=is_active,
        low_stock_only=low_stock_only,
        search=search,
    )
    return PaginatedResponse[RawMaterialResponse](
        items=[inventory_service.serialize_raw_material(item) for item in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/raw-materials",
    response_model=RawMaterialResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a raw material",
    responses={
        403: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate SKU"},
    },
)
def create_raw_material(
    payload: RawMaterialCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INVENTORY_WRITE_ROLES)),
) -> RawMaterialResponse:
    """Create a raw material item and log opening stock if initial_stock > 0."""
    material = inventory_service.create_raw_material(db, payload, current_user.id)
    return inventory_service.serialize_raw_material(material)


@router.get(
    "/raw-materials/{raw_material_id}",
    response_model=RawMaterialResponse,
    summary="Get raw material details",
    responses={404: {"model": ErrorResponse}},
)
def get_raw_material(
    raw_material_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> RawMaterialResponse:
    """Retrieve a single raw material by id."""
    material = inventory_service.get_raw_material_by_id(db, raw_material_id)
    return inventory_service.serialize_raw_material(material)


@router.patch(
    "/raw-materials/{raw_material_id}",
    response_model=RawMaterialResponse,
    summary="Update raw material metadata",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def update_raw_material(
    raw_material_id: int,
    payload: RawMaterialUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*INVENTORY_WRITE_ROLES)),
) -> RawMaterialResponse:
    """Update raw material attributes without bypassing the stock ledger."""
    material = inventory_service.update_raw_material(db, raw_material_id, payload)
    return inventory_service.serialize_raw_material(material)


@router.post(
    "/raw-materials/{raw_material_id}/adjust",
    response_model=InventoryTransactionResponse,
    summary="Adjust raw material stock with audit ledger entry",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate idempotency_key"},
        422: {"model": ErrorResponse, "description": "Insufficient stock"},
    },
)
def adjust_raw_material_stock(
    raw_material_id: int,
    payload: StockAdjustmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INVENTORY_WRITE_ROLES)),
) -> InventoryTransactionResponse:
    """Atomically increment or decrement raw material stock and write a transaction record."""
    tx = inventory_service.adjust_raw_material_stock(
        db,
        raw_material_id=raw_material_id,
        payload=payload,
        performed_by_id=current_user.id,
    )
    return InventoryTransactionResponse.model_validate(tx)


# --- Finished Products ---


@router.get(
    "/products",
    response_model=PaginatedResponse[ProductResponse],
    summary="List finished products with pagination and filtering",
)
def list_products(
    pagination: PaginationParams = Depends(get_pagination_params),
    category: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    low_stock_only: bool = Query(default=False, description="Only return products at or below minimum_stock_level"),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PaginatedResponse[ProductResponse]:
    """Return a paginated list of finished products."""
    items, total, total_pages = inventory_service.list_products(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        category=category,
        is_active=is_active,
        low_stock_only=low_stock_only,
        search=search,
    )
    return PaginatedResponse[ProductResponse](
        items=[inventory_service.serialize_product(item) for item in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a finished product",
    responses={
        403: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate SKU"},
    },
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INVENTORY_WRITE_ROLES)),
) -> ProductResponse:
    """Create a finished product item and log opening stock if initial_stock > 0."""
    product = inventory_service.create_product(db, payload, current_user.id)
    return inventory_service.serialize_product(product)


@router.get(
    "/products/{product_id}",
    response_model=ProductResponse,
    summary="Get finished product details",
    responses={404: {"model": ErrorResponse}},
)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ProductResponse:
    """Retrieve a single finished product by id."""
    product = inventory_service.get_product_by_id(db, product_id)
    return inventory_service.serialize_product(product)


@router.patch(
    "/products/{product_id}",
    response_model=ProductResponse,
    summary="Update finished product metadata",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*INVENTORY_WRITE_ROLES)),
) -> ProductResponse:
    """Update finished product attributes without bypassing the stock ledger."""
    product = inventory_service.update_product(db, product_id, payload)
    return inventory_service.serialize_product(product)


@router.post(
    "/products/{product_id}/adjust",
    response_model=InventoryTransactionResponse,
    summary="Adjust finished product stock with audit ledger entry",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate idempotency_key"},
        422: {"model": ErrorResponse, "description": "Insufficient stock"},
    },
)
def adjust_product_stock(
    product_id: int,
    payload: StockAdjustmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*INVENTORY_WRITE_ROLES)),
) -> InventoryTransactionResponse:
    """Atomically increment or decrement finished product stock and write a transaction record."""
    tx = inventory_service.adjust_product_stock(
        db,
        product_id=product_id,
        payload=payload,
        performed_by_id=current_user.id,
    )
    return InventoryTransactionResponse.model_validate(tx)


# --- Inventory Transaction Ledger ---


@router.get(
    "/transactions",
    response_model=PaginatedResponse[InventoryTransactionResponse],
    summary="List inventory stock movement ledger",
    responses={403: {"model": ErrorResponse}},
)
def list_inventory_transactions(
    pagination: PaginationParams = Depends(get_pagination_params),
    item_type: InventoryItemType | None = Query(default=None),
    raw_material_id: int | None = Query(default=None, ge=1),
    product_id: int | None = Query(default=None, ge=1),
    transaction_type: InventoryTransactionType | None = Query(default=None),
    reference_type: str | None = Query(default=None),
    reference_id: int | None = Query(default=None, ge=1),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*LEDGER_READ_ROLES)),
) -> PaginatedResponse[InventoryTransactionResponse]:
    """Return a paginated, filtered audit ledger of all inventory movements."""
    items, total, total_pages = inventory_service.list_inventory_transactions(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        item_type=item_type,
        raw_material_id=raw_material_id,
        product_id=product_id,
        transaction_type=transaction_type,
        reference_type=reference_type,
        reference_id=reference_id,
        start_date=start_date,
        end_date=end_date,
    )
    return PaginatedResponse[InventoryTransactionResponse](
        items=[InventoryTransactionResponse.model_validate(tx) for tx in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )
