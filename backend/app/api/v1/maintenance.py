"""Machine Registry and Maintenance Logs API routes."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_pagination_params, require_roles
from app.core.constants import (
    MachineStatus,
    MaintenanceLogStatus,
    MaintenancePriority,
    MaintenanceType,
    RoleName,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.maintenance import (
    MachineCreate,
    MachineResponse,
    MachineUpdate,
    MaintenanceLogCompleteRequest,
    MaintenanceLogCreate,
    MaintenanceLogResponse,
)
from app.services import maintenance_service

router = APIRouter(prefix="/maintenance", tags=["Machine Maintenance"])

MAINT_READ_ROLES = (
    RoleName.ADMIN,
    RoleName.MAINTENANCE_MANAGER,
    RoleName.PRODUCTION_MANAGER,
)
MAINT_WRITE_ROLES = (RoleName.ADMIN, RoleName.MAINTENANCE_MANAGER)


# --- Machines ---


@router.get(
    "/machines",
    response_model=PaginatedResponse[MachineResponse],
    summary="List machines with pagination and filtering",
)
def list_machines(
    pagination: PaginationParams = Depends(get_pagination_params),
    status_filter: MachineStatus | None = Query(default=None, alias="status"),
    machine_type: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_READ_ROLES)),
) -> PaginatedResponse[MachineResponse]:
    """Return a paginated, filtered list of factory machines."""
    items, total, total_pages = maintenance_service.list_machines(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        status=status_filter,
        machine_type=machine_type,
        is_active=is_active,
        search=search,
    )
    return PaginatedResponse[MachineResponse](
        items=[MachineResponse.model_validate(m) for m in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/machines",
    response_model=MachineResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new machine",
    responses={403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def create_machine(
    payload: MachineCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_WRITE_ROLES)),
) -> MachineResponse:
    """Register a machine in the factory equipment registry."""
    machine = maintenance_service.create_machine(db, payload)
    return MachineResponse.model_validate(machine)


@router.get(
    "/machines/{machine_id}",
    response_model=MachineResponse,
    summary="Get machine details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_machine(
    machine_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_READ_ROLES)),
) -> MachineResponse:
    """Retrieve a single machine by id."""
    machine = maintenance_service.get_machine_by_id(db, machine_id)
    return MachineResponse.model_validate(machine)


@router.patch(
    "/machines/{machine_id}",
    response_model=MachineResponse,
    summary="Update machine metadata or status",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def update_machine(
    machine_id: int,
    payload: MachineUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_WRITE_ROLES)),
) -> MachineResponse:
    """Update machine details, maintenance schedule, or operational status."""
    machine = maintenance_service.update_machine(db, machine_id, payload)
    return MachineResponse.model_validate(machine)


# --- Maintenance Logs ---


@router.get(
    "/logs",
    response_model=PaginatedResponse[MaintenanceLogResponse],
    summary="List maintenance logs with pagination and filtering",
)
def list_maintenance_logs(
    pagination: PaginationParams = Depends(get_pagination_params),
    machine_id: int | None = Query(default=None, ge=1),
    maintenance_type: MaintenanceType | None = Query(default=None),
    priority: MaintenancePriority | None = Query(default=None),
    status_filter: MaintenanceLogStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_READ_ROLES)),
) -> PaginatedResponse[MaintenanceLogResponse]:
    """Return a paginated, filtered list of maintenance logs."""
    items, total, total_pages = maintenance_service.list_maintenance_logs(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        machine_id=machine_id,
        maintenance_type=maintenance_type,
        priority=priority,
        status=status_filter,
    )
    return PaginatedResponse[MaintenanceLogResponse](
        items=[maintenance_service.serialize_maintenance_log(log) for log in items],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/logs",
    response_model=MaintenanceLogResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule or report a maintenance log",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def create_maintenance_log(
    payload: MaintenanceLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*MAINT_WRITE_ROLES)),
) -> MaintenanceLogResponse:
    """Create a maintenance log in SCHEDULED status."""
    log = maintenance_service.create_maintenance_log(db, payload, current_user.id)
    return maintenance_service.serialize_maintenance_log(log)


@router.get(
    "/logs/{log_id}",
    response_model=MaintenanceLogResponse,
    summary="Get maintenance log details",
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
def get_maintenance_log(
    log_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_READ_ROLES)),
) -> MaintenanceLogResponse:
    """Retrieve a single maintenance log by id."""
    log = maintenance_service.get_maintenance_log_by_id(db, log_id)
    return maintenance_service.serialize_maintenance_log(log)


@router.post(
    "/logs/{log_id}/start",
    response_model=MaintenanceLogResponse,
    summary="Start a scheduled maintenance task",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def start_maintenance_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*MAINT_WRITE_ROLES)),
) -> MaintenanceLogResponse:
    """Transition a SCHEDULED log to IN_PROGRESS and mark the machine UNDER_MAINTENANCE."""
    log = maintenance_service.start_maintenance_log(db, log_id, current_user.id)
    return maintenance_service.serialize_maintenance_log(log)


@router.post(
    "/logs/{log_id}/complete",
    response_model=MaintenanceLogResponse,
    summary="Complete an in-progress maintenance task",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def complete_maintenance_log(
    log_id: int,
    payload: MaintenanceLogCompleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*MAINT_WRITE_ROLES)),
) -> MaintenanceLogResponse:
    """Complete maintenance work, log downtime/cost, and update machine status."""
    log = maintenance_service.complete_maintenance_log(db, log_id, payload, current_user.id)
    return maintenance_service.serialize_maintenance_log(log)


@router.post(
    "/logs/{log_id}/cancel",
    response_model=MaintenanceLogResponse,
    summary="Cancel a scheduled maintenance task",
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def cancel_maintenance_log(
    log_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*MAINT_WRITE_ROLES)),
) -> MaintenanceLogResponse:
    """Cancel a SCHEDULED maintenance log."""
    log = maintenance_service.cancel_maintenance_log(db, log_id)
    return maintenance_service.serialize_maintenance_log(log)
