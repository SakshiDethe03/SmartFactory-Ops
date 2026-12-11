"""Production Order and Material Consumption business service."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    InventoryTransactionType,
    ProductionOrderStatus,
    ReferenceDocumentType,
)
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.bom import BOM, BOMItem
from app.models.production import MaterialConsumption, ProductionOrder
from app.schemas.production import (
    ConsumeMaterialsRequest,
    MaterialConsumptionResponse,
    ProductionCompleteRequest,
    ProductionOrderCreate,
    ProductionOrderResponse,
)
from app.services import inventory_service
from app.services.pagination import paginate_scalars


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"))


def _generate_order_number() -> str:
    today = datetime.now(UTC).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"WO-{today}-{suffix}"


def serialize_consumption(record: MaterialConsumption) -> MaterialConsumptionResponse:
    """Serialize a MaterialConsumption ORM record."""
    return MaterialConsumptionResponse(
        id=record.id,
        production_order_id=record.production_order_id,
        raw_material_id=record.raw_material_id,
        raw_material_sku=record.raw_material.sku,
        raw_material_name=record.raw_material.name,
        unit_of_measure=record.raw_material.unit_of_measure,
        quantity_consumed=record.quantity_consumed,
        consumed_by_id=record.consumed_by_id,
        consumed_at=record.consumed_at,
        idempotency_key=record.idempotency_key,
        notes=record.notes,
    )


def serialize_production_order(po: ProductionOrder) -> ProductionOrderResponse:
    """Serialize a ProductionOrder ORM object with BOM, product, and consumptions."""
    pending_qc = _quantize(
        Decimal(po.quantity_produced)
        - Decimal(po.quantity_passed)
        - Decimal(po.quantity_failed)
        - Decimal(po.quantity_scrapped)
    )
    return ProductionOrderResponse(
        id=po.id,
        order_number=po.order_number,
        product_id=po.product_id,
        product_sku=po.product.sku,
        product_name=po.product.name,
        bom_id=po.bom_id,
        bom_version=po.bom.version,
        status=ProductionOrderStatus(po.status),
        quantity_planned=po.quantity_planned,
        quantity_produced=po.quantity_produced,
        quantity_passed=po.quantity_passed,
        quantity_failed=po.quantity_failed,
        quantity_scrapped=po.quantity_scrapped,
        quantity_pending_qc=pending_qc,
        bom_consumed=po.bom_consumed,
        planned_start_date=po.planned_start_date,
        planned_end_date=po.planned_end_date,
        started_at=po.started_at,
        completed_at=po.completed_at,
        notes=po.notes,
        created_by_id=po.created_by_id,
        consumptions=[serialize_consumption(c) for c in po.consumptions],
        created_at=po.created_at,
        updated_at=po.updated_at,
    )


def get_production_order_by_id(db: Session, order_id: int) -> ProductionOrder:
    """Fetch a Production Order with product, BOM, and consumption records loaded."""
    order = db.scalar(
        select(ProductionOrder)
        .options(
            selectinload(ProductionOrder.product),
            selectinload(ProductionOrder.bom),
            selectinload(ProductionOrder.consumptions).selectinload(
                MaterialConsumption.raw_material
            ),
        )
        .where(ProductionOrder.id == order_id)
    )
    if order is None:
        raise NotFoundError(f"Production order with id {order_id} was not found")
    return order


def list_production_orders(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: ProductionOrderStatus | None = None,
    product_id: int | None = None,
    search: str | None = None,
) -> tuple[list[ProductionOrder], int, int]:
    """Return paginated and filtered Production Orders."""
    query: Select[tuple[ProductionOrder]] = (
        select(ProductionOrder)
        .options(
            selectinload(ProductionOrder.product),
            selectinload(ProductionOrder.bom),
            selectinload(ProductionOrder.consumptions).selectinload(
                MaterialConsumption.raw_material
            ),
        )
        .order_by(ProductionOrder.id.desc())
    )
    if status is not None:
        query = query.where(ProductionOrder.status == status.value)
    if product_id is not None:
        query = query.where(ProductionOrder.product_id == product_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                ProductionOrder.order_number.ilike(pattern),
                ProductionOrder.notes.ilike(pattern),
            )
        )
    return paginate_scalars(db, query, page, page_size)


def create_production_order(
    db: Session,
    payload: ProductionOrderCreate,
    created_by_id: int,
) -> ProductionOrder:
    """Schedule a new Production Order in PLANNED status."""
    product = inventory_service.get_product_by_id(db, payload.product_id)
    if not product.is_active:
        raise BusinessRuleError(f"Product '{product.sku}' is inactive")

    bom = db.scalar(
        select(BOM)
        .options(selectinload(BOM.items))
        .where(BOM.id == payload.bom_id)
    )
    if bom is None:
        raise NotFoundError(f"BOM with id {payload.bom_id} was not found")
    if bom.product_id != product.id:
        raise BusinessRuleError(
            f"BOM {bom.id} belongs to product {bom.product_id}, not product {product.id}"
        )
    if not bom.is_active:
        raise BusinessRuleError(f"BOM '{bom.name}' (v{bom.version}) is inactive")
    if not bom.items:
        raise BusinessRuleError("BOM must contain at least one raw material item")

    order_number = (
        payload.order_number.strip().upper()
        if payload.order_number
        else _generate_order_number()
    )
    existing = db.scalar(
        select(ProductionOrder.id).where(func.upper(ProductionOrder.order_number) == order_number)
    )
    if existing is not None:
        raise ConflictError(f"Production order '{order_number}' already exists")

    order = ProductionOrder(
        order_number=order_number,
        product_id=product.id,
        bom_id=bom.id,
        status=ProductionOrderStatus.PLANNED.value,
        quantity_planned=_quantize(payload.quantity_planned),
        planned_start_date=payload.planned_start_date,
        planned_end_date=payload.planned_end_date,
        notes=payload.notes,
        created_by_id=created_by_id,
    )
    db.add(order)
    db.commit()
    return get_production_order_by_id(db, order.id)


def start_production_order(db: Session, order_id: int) -> ProductionOrder:
    """Transition a PLANNED production order to IN_PROGRESS."""
    order = db.scalar(
        select(ProductionOrder)
        .where(ProductionOrder.id == order_id)
        .with_for_update()
    )
    if order is None:
        raise NotFoundError(f"Production order with id {order_id} was not found")

    if order.status != ProductionOrderStatus.PLANNED.value:
        raise BusinessRuleError(
            f"Only PLANNED production orders can be started (current status: {order.status})"
        )

    order.status = ProductionOrderStatus.IN_PROGRESS.value
    order.started_at = datetime.now(UTC)
    db.commit()
    return get_production_order_by_id(db, order.id)


def consume_materials(
    db: Session,
    order_id: int,
    payload: ConsumeMaterialsRequest,
    consumed_by_id: int,
) -> ProductionOrder:
    """Atomically deduct raw materials for an IN_PROGRESS production order.

    Prevents negative balances, missing materials, and duplicate BOM/idempotent deductions.
    """
    order = db.scalar(
        select(ProductionOrder)
        .options(selectinload(ProductionOrder.bom).selectinload(BOM.items))
        .where(ProductionOrder.id == order_id)
        .with_for_update()
    )
    if order is None:
        raise NotFoundError(f"Production order with id {order_id} was not found")

    if order.status != ProductionOrderStatus.IN_PROGRESS.value:
        raise BusinessRuleError(
            f"Materials can only be consumed when production order is IN_PROGRESS "
            f"(current status: {order.status})"
        )

    is_standard_bom = payload.items is None
    if is_standard_bom and order.bom_consumed:
        raise ConflictError(
            f"Standard BOM materials have already been consumed for production order '{order.order_number}'"
        )

    if is_standard_bom:
        lines: list[tuple[int, Decimal]] = [
            (
                bom_item.raw_material_id,
                _quantize(Decimal(bom_item.quantity_per_unit) * Decimal(order.quantity_planned)),
            )
            for bom_item in order.bom.items
        ]
        order.bom_consumed = True
    else:
        lines = [(item.raw_material_id, _quantize(item.quantity)) for item in payload.items or []]

    for raw_material_id, qty in lines:
        if payload.idempotency_key:
            line_key = f"{payload.idempotency_key}:RM:{raw_material_id}"
        elif is_standard_bom:
            line_key = f"WO-{order.id}-BOM-RM-{raw_material_id}"
        else:
            line_key = None

        if line_key:
            existing_mc = db.scalar(
                select(MaterialConsumption.id).where(
                    MaterialConsumption.idempotency_key == line_key
                )
            )
            if existing_mc is not None:
                raise ConflictError(
                    f"Duplicate material consumption prevented for key '{line_key}'"
                )

        inventory_service.record_raw_material_movement(
            db,
            raw_material_id=raw_material_id,
            transaction_type=InventoryTransactionType.CONSUMPTION,
            delta_sign=-1,
            quantity=qty,
            reference_type=ReferenceDocumentType.PRODUCTION_ORDER,
            reference_id=order.id,
            performed_by_id=consumed_by_id,
            idempotency_key=line_key,
            notes=payload.notes or f"Material consumed for {order.order_number}",
            commit=False,
        )

        db.add(
            MaterialConsumption(
                production_order_id=order.id,
                raw_material_id=raw_material_id,
                quantity_consumed=qty,
                consumed_by_id=consumed_by_id,
                idempotency_key=line_key,
                notes=payload.notes,
            )
        )

    db.commit()
    return get_production_order_by_id(db, order.id)


def complete_production_order(
    db: Session,
    order_id: int,
    payload: ProductionCompleteRequest,
) -> ProductionOrder:
    """Complete an IN_PROGRESS production order after material consumption."""
    order = db.scalar(
        select(ProductionOrder)
        .options(selectinload(ProductionOrder.consumptions))
        .where(ProductionOrder.id == order_id)
        .with_for_update()
    )
    if order is None:
        raise NotFoundError(f"Production order with id {order_id} was not found")

    if order.status != ProductionOrderStatus.IN_PROGRESS.value:
        raise BusinessRuleError(
            f"Only IN_PROGRESS production orders can be completed (current status: {order.status})"
        )

    if not order.consumptions:
        raise BusinessRuleError(
            "Cannot complete production order before consuming raw materials"
        )

    qty_produced = _quantize(payload.quantity_produced)
    if qty_produced > _quantize(Decimal(order.quantity_planned)):
        raise BusinessRuleError(
            f"quantity_produced ({qty_produced}) cannot exceed quantity_planned ({order.quantity_planned})"
        )

    order.quantity_produced = qty_produced
    order.status = ProductionOrderStatus.COMPLETED.value
    order.completed_at = datetime.now(UTC)
    if payload.notes:
        order.notes = payload.notes

    db.commit()
    return get_production_order_by_id(db, order.id)


def cancel_production_order(db: Session, order_id: int) -> ProductionOrder:
    """Cancel a PLANNED production order prior to execution."""
    order = db.scalar(
        select(ProductionOrder)
        .where(ProductionOrder.id == order_id)
        .with_for_update()
    )
    if order is None:
        raise NotFoundError(f"Production order with id {order_id} was not found")

    if order.status != ProductionOrderStatus.PLANNED.value:
        raise BusinessRuleError(
            f"Only PLANNED production orders can be cancelled (current status: {order.status})"
        )

    order.status = ProductionOrderStatus.CANCELLED.value
    db.commit()
    return get_production_order_by_id(db, order.id)
