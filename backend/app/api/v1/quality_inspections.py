"""Quality Control Inspection API routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import QualityInspectionResult, RoleName
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.quality import QualityInspectionCreate, QualityInspectionResponse
from app.services import quality_service

router = APIRouter(prefix="/quality-inspections", tags=["Quality Control"])

QC_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.QUALITY_INSPECTOR,
    RoleName.PRODUCTION_MANAGER,
    RoleName.INVENTORY_MANAGER,
)
QC_WRITE_ROLES = (RoleName.ADMIN, RoleName.QUALITY_INSPECTOR)


@router.get(
    "",
    response_model=PaginatedResponse[QualityInspectionResponse],
    summary="List quality inspections with pagination and filtering",
)
def list_quality_inspections(
    pagination: PaginationParams = Depends(get_pagination_params),
    production_order_id: int | None = Query(default=None, ge=1),
    product_id: int | None = Query(default=None, ge=1),
    result: QualityInspectionResult | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*QC_READ_ROLES)),
) -> PaginatedResponse[QualityInspectionResponse]:
    """Return a paginated, filtered list of quality inspections."""
    items, total, total_pages = quality_service.list_inspections(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        production_order_id=production_order_id,
        product_id=product_id,
        result=result,
    )
    return PaginatedResponse[QualityInspectionResponse](
        items=[quality_service.serialize_inspection(item) for item in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=QualityInspectionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record quality inspection and release passed units to finished goods inventory",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Duplicate inspection or idempotency_key"},
        422: {"model": ErrorResponse, "description": "Quantity or order status validation error"},
    },
)
def create_quality_inspection(
    payload: QualityInspectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*QC_WRITE_ROLES)),
) -> QualityInspectionResponse:
    """Validate inspected quantities and atomically release passed units into finished goods stock."""
    inspection = quality_service.create_quality_inspection(db, payload, current_user.id)
    return quality_service.serialize_inspection(inspection)


@router.get(
    "/{inspection_id}",
    response_model=QualityInspectionResponse,
    summary="Get quality inspection details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_quality_inspection(
    inspection_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*QC_READ_ROLES)),
) -> QualityInspectionResponse:
    """Retrieve a single quality inspection record by id."""
    inspection = quality_service.get_inspection_by_id(db, inspection_id)
    return quality_service.serialize_inspection(inspection)
