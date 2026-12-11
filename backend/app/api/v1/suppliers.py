"""Supplier management API routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.supplier import SupplierCreate, SupplierResponse, SupplierUpdate
from app.services import supplier_service

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])

SUPPLIER_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.INVENTORY_MANAGER,
    RoleName.PRODUCTION_MANAGER,
)
SUPPLIER_WRITE_ROLES = (RoleName.ADMIN, RoleName.INVENTORY_MANAGER)


@router.get(
    "",
    response_model=PaginatedResponse[SupplierResponse],
    summary="List suppliers with pagination and filtering",
)
def list_suppliers(
    pagination: PaginationParams = Depends(get_pagination_params),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*SUPPLIER_READ_ROLES)),
) -> PaginatedResponse[SupplierResponse]:
    """Return a paginated, filtered list of suppliers."""
    items, total, total_pages = supplier_service.list_suppliers(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        is_active=is_active,
        search=search,
    )
    return PaginatedResponse[SupplierResponse](
        items=[SupplierResponse.model_validate(s) for s in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a supplier",
    responses={
        403: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate supplier code"},
    },
)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*SUPPLIER_WRITE_ROLES)),
) -> SupplierResponse:
    """Register a new raw material supplier."""
    supplier = supplier_service.create_supplier(db, payload)
    return SupplierResponse.model_validate(supplier)


@router.get(
    "/{supplier_id}",
    response_model=SupplierResponse,
    summary="Get supplier details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*SUPPLIER_READ_ROLES)),
) -> SupplierResponse:
    """Retrieve a single supplier by id."""
    supplier = supplier_service.get_supplier_by_id(db, supplier_id)
    return SupplierResponse.model_validate(supplier)


@router.patch(
    "/{supplier_id}",
    response_model=SupplierResponse,
    summary="Update supplier details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def update_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*SUPPLIER_WRITE_ROLES)),
) -> SupplierResponse:
    """Update supplier contact, lead time, or active status."""
    supplier = supplier_service.update_supplier(db, supplier_id, payload)
    return SupplierResponse.model_validate(supplier)
