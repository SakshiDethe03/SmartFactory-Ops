"""Machine registry and maintenance log business service."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    MachineStatus,
    MaintenanceLogStatus,
    MaintenancePriority,
    MaintenanceType,
)
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.maintenance import Machine, MaintenanceLog
from app.schemas.maintenance import (
    MachineCreate,
    MachineUpdate,
    MaintenanceLogCompleteRequest,
    MaintenanceLogCreate,
    MaintenanceLogResponse,
)
from app.services.pagination import paginate_scalars


def _generate_log_number() -> str:
    today = datetime.now(UTC).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"MNT-{today}-{suffix}"


def serialize_maintenance_log(log: MaintenanceLog) -> MaintenanceLogResponse:
    """Serialize a MaintenanceLog ORM record with machine metadata."""
    return MaintenanceLogResponse(
        id=log.id,
        log_number=log.log_number,
        machine_id=log.machine_id,
        machine_code=log.machine.machine_code,
        machine_name=log.machine.name,
        maintenance_type=MaintenanceType(log.maintenance_type),
        priority=MaintenancePriority(log.priority),
        status=MaintenanceLogStatus(log.status),
        title=log.title,
        description=log.description,
        scheduled_date=log.scheduled_date,
        started_at=log.started_at,
        completed_at=log.completed_at,
        downtime_hours=log.downtime_hours,
        cost=log.cost,
        performed_by_id=log.performed_by_id,
        resolution_notes=log.resolution_notes,
        created_at=log.created_at,
        updated_at=log.updated_at,
    )


# --- Machines ---


def get_machine_by_id(db: Session, machine_id: int) -> Machine:
    """Fetch a machine by id or raise NotFoundError."""
    machine = db.scalar(select(Machine).where(Machine.id == machine_id))
    if machine is None:
        raise NotFoundError(f"Machine with id {machine_id} was not found")
    return machine


def list_machines(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: MachineStatus | None = None,
    machine_type: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
) -> tuple[list[Machine], int, int]:
    """Return paginated and filtered machines."""
    query: Select[tuple[Machine]] = select(Machine).order_by(Machine.id.asc())
    if status is not None:
        query = query.where(Machine.status == status.value)
    if machine_type:
        query = query.where(Machine.machine_type == machine_type.strip())
    if is_active is not None:
        query = query.where(Machine.is_active == is_active)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                Machine.machine_code.ilike(pattern),
                Machine.name.ilike(pattern),
                Machine.location.ilike(pattern),
            )
        )
    return paginate_scalars(db, query, page, page_size)


def create_machine(db: Session, payload: MachineCreate) -> Machine:
    """Register a new factory machine."""
    code = payload.machine_code.strip().upper()
    if db.scalar(select(Machine.id).where(func.upper(Machine.machine_code) == code)) is not None:
        raise ConflictError(f"Machine with code '{code}' already exists")

    serial = payload.serial_number.strip() if payload.serial_number else None
    if serial and db.scalar(select(Machine.id).where(Machine.serial_number == serial)) is not None:
        raise ConflictError(f"Machine with serial number '{serial}' already exists")

    machine = Machine(
        machine_code=code,
        name=payload.name.strip(),
        machine_type=payload.machine_type.strip(),
        location=payload.location.strip() if payload.location else None,
        manufacturer=payload.manufacturer.strip() if payload.manufacturer else None,
        model_number=payload.model_number.strip() if payload.model_number else None,
        serial_number=serial,
        status=payload.status.value,
        purchase_date=payload.purchase_date,
        last_maintenance_date=payload.last_maintenance_date,
        next_maintenance_date=payload.next_maintenance_date,
        is_active=payload.is_active,
        notes=payload.notes,
    )
    db.add(machine)
    db.commit()
    db.refresh(machine)
    return machine


def update_machine(db: Session, machine_id: int, payload: MachineUpdate) -> Machine:
    """Update machine details, maintenance schedule, or operational status."""
    machine = get_machine_by_id(db, machine_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "status" and value is not None:
            value = value.value if isinstance(value, MachineStatus) else value
        elif isinstance(value, str):
            value = value.strip()
        setattr(machine, field, value)
    db.commit()
    db.refresh(machine)
    return machine


# --- Maintenance Logs ---


def get_maintenance_log_by_id(db: Session, log_id: int) -> MaintenanceLog:
    """Fetch a maintenance log by id with machine details loaded."""
    log = db.scalar(
        select(MaintenanceLog)
        .options(selectinload(MaintenanceLog.machine))
        .where(MaintenanceLog.id == log_id)
    )
    if log is None:
        raise NotFoundError(f"Maintenance log with id {log_id} was not found")
    return log


def list_maintenance_logs(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    machine_id: int | None = None,
    maintenance_type: MaintenanceType | None = None,
    priority: MaintenancePriority | None = None,
    status: MaintenanceLogStatus | None = None,
) -> tuple[list[MaintenanceLog], int, int]:
    """Return paginated and filtered maintenance logs."""
    query: Select[tuple[MaintenanceLog]] = (
        select(MaintenanceLog)
        .options(selectinload(MaintenanceLog.machine))
        .order_by(MaintenanceLog.id.desc())
    )
    if machine_id is not None:
        query = query.where(MaintenanceLog.machine_id == machine_id)
    if maintenance_type is not None:
        query = query.where(MaintenanceLog.maintenance_type == maintenance_type.value)
    if priority is not None:
        query = query.where(MaintenanceLog.priority == priority.value)
    if status is not None:
        query = query.where(MaintenanceLog.status == status.value)
    return paginate_scalars(db, query, page, page_size)


def create_maintenance_log(
    db: Session,
    payload: MaintenanceLogCreate,
    performed_by_id: int,
) -> MaintenanceLog:
    """Create a scheduled maintenance task or breakdown log for an active machine."""
    machine = get_machine_by_id(db, payload.machine_id)
    if not machine.is_active:
        raise BusinessRuleError(f"Machine '{machine.machine_code}' is inactive")

    log_number = (
        payload.log_number.strip().upper()
        if payload.log_number
        else _generate_log_number()
    )
    if db.scalar(select(MaintenanceLog.id).where(func.upper(MaintenanceLog.log_number) == log_number)) is not None:
        raise ConflictError(f"Maintenance log '{log_number}' already exists")

    log = MaintenanceLog(
        log_number=log_number,
        machine_id=machine.id,
        maintenance_type=payload.maintenance_type.value,
        priority=payload.priority.value,
        status=MaintenanceLogStatus.SCHEDULED.value,
        title=payload.title.strip(),
        description=payload.description,
        scheduled_date=payload.scheduled_date,
        performed_by_id=performed_by_id,
    )
    db.add(log)
    db.commit()
    return get_maintenance_log_by_id(db, log.id)


def start_maintenance_log(
    db: Session,
    log_id: int,
    performed_by_id: int,
) -> MaintenanceLog:
    """Start a SCHEDULED maintenance task and mark the machine UNDER_MAINTENANCE."""
    log = db.scalar(
        select(MaintenanceLog)
        .where(MaintenanceLog.id == log_id)
        .with_for_update()
    )
    if log is None:
        raise NotFoundError(f"Maintenance log with id {log_id} was not found")

    if log.status != MaintenanceLogStatus.SCHEDULED.value:
        raise BusinessRuleError(
            f"Only SCHEDULED maintenance logs can be started (current status: {log.status})"
        )

    machine = db.scalar(
        select(Machine).where(Machine.id == log.machine_id).with_for_update()
    )
    if machine is None:
        raise NotFoundError(f"Machine with id {log.machine_id} was not found")

    log.status = MaintenanceLogStatus.IN_PROGRESS.value
    log.started_at = datetime.now(UTC)
    log.performed_by_id = performed_by_id

    if machine.status != MachineStatus.OUT_OF_SERVICE.value:
        machine.status = MachineStatus.UNDER_MAINTENANCE.value

    db.commit()
    return get_maintenance_log_by_id(db, log.id)


def complete_maintenance_log(
    db: Session,
    log_id: int,
    payload: MaintenanceLogCompleteRequest,
    performed_by_id: int,
) -> MaintenanceLog:
    """Complete an IN_PROGRESS maintenance task and update machine status & dates."""
    log = db.scalar(
        select(MaintenanceLog)
        .where(MaintenanceLog.id == log_id)
        .with_for_update()
    )
    if log is None:
        raise NotFoundError(f"Maintenance log with id {log_id} was not found")

    if log.status != MaintenanceLogStatus.IN_PROGRESS.value:
        raise BusinessRuleError(
            f"Only IN_PROGRESS maintenance logs can be completed (current status: {log.status})"
        )

    machine = db.scalar(
        select(Machine).where(Machine.id == log.machine_id).with_for_update()
    )
    if machine is None:
        raise NotFoundError(f"Machine with id {log.machine_id} was not found")

    log.status = MaintenanceLogStatus.COMPLETED.value
    log.completed_at = datetime.now(UTC)
    log.downtime_hours = payload.downtime_hours.quantize(Decimal("0.01"))
    log.cost = payload.cost.quantize(Decimal("0.01"))
    log.resolution_notes = payload.resolution_notes.strip()
    log.performed_by_id = performed_by_id

    machine.last_maintenance_date = date.today()
    if payload.next_maintenance_date is not None:
        machine.next_maintenance_date = payload.next_maintenance_date

    other_active_logs = int(
        db.scalar(
            select(func.count(MaintenanceLog.id)).where(
                MaintenanceLog.machine_id == machine.id,
                MaintenanceLog.id != log.id,
                MaintenanceLog.status == MaintenanceLogStatus.IN_PROGRESS.value,
            )
        )
        or 0
    )
    if other_active_logs == 0:
        machine.status = payload.machine_status_after.value

    db.commit()
    return get_maintenance_log_by_id(db, log.id)


def cancel_maintenance_log(db: Session, log_id: int) -> MaintenanceLog:
    """Cancel a SCHEDULED maintenance log prior to execution."""
    log = db.scalar(
        select(MaintenanceLog)
        .where(MaintenanceLog.id == log_id)
        .with_for_update()
    )
    if log is None:
        raise NotFoundError(f"Maintenance log with id {log_id} was not found")

    if log.status != MaintenanceLogStatus.SCHEDULED.value:
        raise BusinessRuleError(
            f"Only SCHEDULED maintenance logs can be cancelled (current status: {log.status})"
        )

    log.status = MaintenanceLogStatus.CANCELLED.value
    db.commit()
    return get_maintenance_log_by_id(db, log.id)
