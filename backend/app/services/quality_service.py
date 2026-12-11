"""Quality Control Inspection service releasing approved finished goods to inventory."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    InventoryTransactionType,
    ProductionOrderStatus,
    QualityInspectionResult,
    ReferenceDocumentType,
)
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.production import ProductionOrder
from app.models.quality import QualityInspection
from app.schemas.quality import QualityInspectionCreate, QualityInspectionResponse
from app.services import inventory_service
from app.services.pagination import paginate_scalars


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"))


def _generate_inspection_number() -> str:
    today = datetime.now(UTC).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"QC-{today}-{suffix}"


def serialize_inspection(inspection: QualityInspection) -> QualityInspectionResponse:
    """Serialize a QualityInspection ORM object."""
    return QualityInspectionResponse(
        id=inspection.id,
        inspection_number=inspection.inspection_number,
        production_order_id=inspection.production_order_id,
        production_order_number=inspection.production_order.order_number,
        product_id=inspection.product_id,
        product_sku=inspection.product.sku,
        product_name=inspection.product.name,
        inspector_id=inspection.inspector_id,
        quantity_inspected=inspection.quantity_inspected,
        quantity_passed=inspection.quantity_passed,
        quantity_failed=inspection.quantity_failed,
        quantity_scrapped=inspection.quantity_scrapped,
        result=QualityInspectionResult(inspection.result),
        defect_notes=inspection.defect_notes,
        idempotency_key=inspection.idempotency_key,
        inspected_at=inspection.inspected_at,
        created_at=inspection.created_at,
        updated_at=inspection.updated_at,
    )


def get_inspection_by_id(db: Session, inspection_id: int) -> QualityInspection:
    """Fetch a Quality Inspection by id with production order and product loaded."""
    inspection = db.scalar(
        select(QualityInspection)
        .options(
            selectinload(QualityInspection.production_order),
            selectinload(QualityInspection.product),
        )
        .where(QualityInspection.id == inspection_id)
    )
    if inspection is None:
        raise NotFoundError(f"Quality inspection with id {inspection_id} was not found")
    return inspection


def list_inspections(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    production_order_id: int | None = None,
    product_id: int | None = None,
    result: QualityInspectionResult | None = None,
) -> tuple[list[QualityInspection], int, int]:
    """Return paginated and filtered Quality Inspections."""
    query: Select[tuple[QualityInspection]] = (
        select(QualityInspection)
        .options(
            selectinload(QualityInspection.production_order),
            selectinload(QualityInspection.product),
        )
        .order_by(QualityInspection.id.desc())
    )
    if production_order_id is not None:
        query = query.where(QualityInspection.production_order_id == production_order_id)
    if product_id is not None:
        query = query.where(QualityInspection.product_id == product_id)
    if result is not None:
        query = query.where(QualityInspection.result == result.value)
    return paginate_scalars(db, query, page, page_size)


def create_quality_inspection(
    db: Session,
    payload: QualityInspectionCreate,
    inspector_id: int,
) -> QualityInspection:
    """Validate produced quantities and release passed units into Finished Goods Inventory."""
    if payload.idempotency_key:
        existing_key = db.scalar(
            select(QualityInspection.id).where(
                QualityInspection.idempotency_key == payload.idempotency_key
            )
        )
        if existing_key is not None:
            raise ConflictError(
                f"Duplicate quality inspection prevented for idempotency_key '{payload.idempotency_key}'"
            )

    inspection_number = (
        payload.inspection_number.strip().upper()
        if payload.inspection_number
        else _generate_inspection_number()
    )
    existing_num = db.scalar(
        select(QualityInspection.id).where(
            func.upper(QualityInspection.inspection_number) == inspection_number
        )
    )
    if existing_num is not None:
        raise ConflictError(f"Quality inspection '{inspection_number}' already exists")

    po = db.scalar(
        select(ProductionOrder)
        .where(ProductionOrder.id == payload.production_order_id)
        .with_for_update()
    )
    if po is None:
        raise NotFoundError(
            f"Production order with id {payload.production_order_id} was not found"
        )

    if po.status != ProductionOrderStatus.COMPLETED.value:
        raise BusinessRuleError(
            f"Quality inspection can only be performed on COMPLETED production orders "
            f"(current status: {po.status})"
        )

    qty_inspected = _quantize(payload.quantity_inspected)
    qty_passed = _quantize(payload.quantity_passed)
    qty_failed = _quantize(payload.quantity_failed)
    qty_scrapped = _quantize(payload.quantity_scrapped)

    if qty_passed + qty_failed + qty_scrapped != qty_inspected:
        raise BusinessRuleError(
            "Quality inspection quantities must balance: passed + failed + scrapped == inspected"
        )

    already_inspected = _quantize(
        Decimal(po.quantity_passed) + Decimal(po.quantity_failed) + Decimal(po.quantity_scrapped)
    )
    remaining_to_inspect = _quantize(Decimal(po.quantity_produced) - already_inspected)
    if qty_inspected > remaining_to_inspect:
        raise BusinessRuleError(
            f"Cannot inspect {qty_inspected} units: only {remaining_to_inspect} uninspected "
            f"units remain out of {po.quantity_produced} produced"
        )

    if qty_passed == qty_inspected:
        qc_result = QualityInspectionResult.PASSED
    elif qty_passed == Decimal("0.0000"):
        qc_result = QualityInspectionResult.FAILED
    else:
        qc_result = QualityInspectionResult.PARTIAL_PASS

    po.quantity_passed = _quantize(Decimal(po.quantity_passed) + qty_passed)
    po.quantity_failed = _quantize(Decimal(po.quantity_failed) + qty_failed)
    po.quantity_scrapped = _quantize(Decimal(po.quantity_scrapped) + qty_scrapped)

    inspection = QualityInspection(
        inspection_number=inspection_number,
        production_order_id=po.id,
        product_id=po.product_id,
        inspector_id=inspector_id,
        quantity_inspected=qty_inspected,
        quantity_passed=qty_passed,
        quantity_failed=qty_failed,
        quantity_scrapped=qty_scrapped,
        result=qc_result.value,
        defect_notes=payload.defect_notes,
        idempotency_key=payload.idempotency_key,
    )
    db.add(inspection)
    db.flush()

    if qty_passed > Decimal("0.0000"):
        inventory_service.record_product_movement(
            db,
            product_id=po.product_id,
            transaction_type=InventoryTransactionType.PRODUCTION_OUTPUT,
            delta_sign=1,
            quantity=qty_passed,
            reference_type=ReferenceDocumentType.QUALITY_INSPECTION,
            reference_id=inspection.id,
            performed_by_id=inspector_id,
            idempotency_key=f"QC-{inspection.id}-FG-{po.product_id}",
            notes=(
                f"QC release {inspection.inspection_number} for production order {po.order_number}"
            ),
            commit=False,
        )

    db.commit()
    return get_inspection_by_id(db, inspection.id)
