"""Bill of Materials (BOM) API routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.bom import BOMCreate, BOMResponse, BOMUpdate
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.services import bom_service

router = APIRouter(prefix="/boms", tags=["Bill of Materials (BOM)"])

BOM_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.PRODUCTION_MANAGER,
    RoleName.INVENTORY_MANAGER,
    RoleName.QUALITY_INSPECTOR,
)
BOM_WRITE_ROLES = (RoleName.ADMIN, RoleName.PRODUCTION_MANAGER)


@router.get(
    "",
    response_model=PaginatedResponse[BOMResponse],
    summary="List Bills of Materials with pagination and filtering",
)
def list_boms(
    pagination: PaginationParams = Depends(get_pagination_params),
    product_id: int | None = Query(default=None, ge=1),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*BOM_READ_ROLES)),
) -> PaginatedResponse[BOMResponse]:
    """Return a paginated, filtered list of Bills of Materials."""
    items, total, total_pages = bom_service.list_boms(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        product_id=product_id,
        is_active=is_active,
    )
    return PaginatedResponse[BOMResponse](
        items=[bom_service.serialize_bom(bom) for bom in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=BOMResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a Bill of Materials",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate BOM version for product"},
        422: {"model": ErrorResponse},
    },
)
def create_bom(
    payload: BOMCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*BOM_WRITE_ROLES)),
) -> BOMResponse:
    """Create a manufacturing recipe (BOM) linking raw materials to a finished product."""
    bom = bom_service.create_bom(db, payload, current_user.id)
    return bom_service.serialize_bom(bom)


@router.get(
    "/{bom_id}",
    response_model=BOMResponse,
    summary="Get Bill of Materials details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_bom(
    bom_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*BOM_READ_ROLES)),
) -> BOMResponse:
    """Retrieve a single Bill of Materials by id."""
    bom = bom_service.get_bom_by_id(db, bom_id)
    return bom_service.serialize_bom(bom)


@router.patch(
    "/{bom_id}",
    response_model=BOMResponse,
    summary="Update a Bill of Materials",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def update_bom(
    bom_id: int,
    payload: BOMUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*BOM_WRITE_ROLES)),
) -> BOMResponse:
    """Update BOM metadata or component recipe lines."""
    bom = bom_service.update_bom(db, bom_id, payload)
    return bom_service.serialize_bom(bom)
