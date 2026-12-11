"""Procurement & Purchase Order business service."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import PurchaseOrderStatus
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.raw_material import RawMaterial
from app.schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderItemCreate,
    PurchaseOrderItemResponse,
    PurchaseOrderResponse,
    PurchaseOrderUpdate,
)
from app.services.pagination import paginate_scalars
from app.services.supplier_service import get_supplier_by_id


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"))


def _generate_po_number() -> str:
    today = datetime.now(UTC).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"PO-{today}-{suffix}"


def serialize_purchase_order(po: PurchaseOrder) -> PurchaseOrderResponse:
    """Serialize a PurchaseOrder ORM object with supplier and line item details."""
    items_resp = [
        PurchaseOrderItemResponse(
            id=item.id,
            raw_material_id=item.raw_material_id,
            raw_material_sku=item.raw_material.sku,
            raw_material_name=item.raw_material.name,
            unit_of_measure=item.raw_material.unit_of_measure,
            quantity_ordered=item.quantity_ordered,
            quantity_received=item.quantity_received,
            quantity_remaining=_quantize(item.quantity_ordered - item.quantity_received),
            unit_price=item.unit_price,
            line_total=item.line_total,
        )
        for item in po.items
    ]
    return PurchaseOrderResponse(
        id=po.id,
        po_number=po.po_number,
        supplier_id=po.supplier_id,
        supplier_code=po.supplier.code,
        supplier_name=po.supplier.name,
        status=PurchaseOrderStatus(po.status),
        order_date=po.order_date,
        expected_delivery_date=po.expected_delivery_date,
        total_amount=po.total_amount,
        notes=po.notes,
        created_by_id=po.created_by_id,
        approved_by_id=po.approved_by_id,
        approved_at=po.approved_at,
        items=items_resp,
        created_at=po.created_at,
        updated_at=po.updated_at,
    )


def get_purchase_order_by_id(db: Session, po_id: int) -> PurchaseOrder:
    """Fetch a Purchase Order with supplier and items loaded."""
    po = db.scalar(
        select(PurchaseOrder)
        .options(
            selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.raw_material),
        )
        .where(PurchaseOrder.id == po_id)
    )
    if po is None:
        raise NotFoundError(f"Purchase order with id {po_id} was not found")
    return po


def list_purchase_orders(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: PurchaseOrderStatus | None = None,
    supplier_id: int | None = None,
    search: str | None = None,
) -> tuple[list[PurchaseOrder], int, int]:
    """Return paginated and filtered Purchase Orders."""
    query: Select[tuple[PurchaseOrder]] = (
        select(PurchaseOrder)
        .options(
            selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.raw_material),
        )
        .order_by(PurchaseOrder.id.desc())
    )
    if status is not None:
        query = query.where(PurchaseOrder.status == status.value)
    if supplier_id is not None:
        query = query.where(PurchaseOrder.supplier_id == supplier_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                PurchaseOrder.po_number.ilike(pattern),
                PurchaseOrder.notes.ilike(pattern),
            )
        )
    return paginate_scalars(db, query, page, page_size)


def _build_po_items(
    db: Session,
    item_payloads: list[PurchaseOrderItemCreate],
) -> tuple[list[PurchaseOrderItem], Decimal]:
    """Validate raw materials and construct PurchaseOrderItem models + total amount."""
    material_ids = [item.raw_material_id for item in item_payloads]
    materials = {
        rm.id: rm
        for rm in db.scalars(select(RawMaterial).where(RawMaterial.id.in_(material_ids))).all()
    }

    items: list[PurchaseOrderItem] = []
    total_amount = Decimal("0.0000")
    for payload in item_payloads:
        material = materials.get(payload.raw_material_id)
        if material is None:
            raise NotFoundError(f"Raw material with id {payload.raw_material_id} was not found")
        if not material.is_active:
            raise BusinessRuleError(f"Raw material '{material.sku}' is inactive and cannot be ordered")

        unit_price = _quantize(
            payload.unit_price if payload.unit_price is not None else Decimal(material.unit_cost)
        )
        qty_ordered = _quantize(payload.quantity_ordered)
        line_total = _quantize(qty_ordered * unit_price)
        total_amount += line_total

        items.append(
            PurchaseOrderItem(
                raw_material_id=material.id,
                quantity_ordered=qty_ordered,
                quantity_received=Decimal("0.0000"),
                unit_price=unit_price,
                line_total=line_total,
            )
        )

    return items, _quantize(total_amount)


def create_purchase_order(
    db: Session,
    payload: PurchaseOrderCreate,
    created_by_id: int,
) -> PurchaseOrder:
    """Create a Purchase Order in DRAFT status inside a transaction."""
    supplier = get_supplier_by_id(db, payload.supplier_id)
    if not supplier.is_active:
        raise BusinessRuleError(f"Supplier '{supplier.code}' is inactive")

    po_number = payload.po_number.strip().upper() if payload.po_number else _generate_po_number()
    existing = db.scalar(
        select(PurchaseOrder.id).where(func.upper(PurchaseOrder.po_number) == po_number)
    )
    if existing is not None:
        raise ConflictError(f"Purchase order '{po_number}' already exists")

    items, total_amount = _build_po_items(db, payload.items)

    po = PurchaseOrder(
        po_number=po_number,
        supplier_id=supplier.id,
        status=PurchaseOrderStatus.DRAFT.value,
        order_date=payload.order_date or date.today(),
        expected_delivery_date=payload.expected_delivery_date,
        total_amount=total_amount,
        notes=payload.notes,
        created_by_id=created_by_id,
        items=items,
    )
    db.add(po)
    db.commit()
    return get_purchase_order_by_id(db, po.id)


def update_purchase_order(
    db: Session,
    po_id: int,
    payload: PurchaseOrderUpdate,
) -> PurchaseOrder:
    """Update a Purchase Order only while it remains in DRAFT status."""
    po = get_purchase_order_by_id(db, po_id)
    if po.status != PurchaseOrderStatus.DRAFT.value:
        raise BusinessRuleError(
            f"Only DRAFT purchase orders can be edited (current status: {po.status})"
        )

    if payload.expected_delivery_date is not None:
        if payload.expected_delivery_date < po.order_date:
            raise BusinessRuleError("expected_delivery_date cannot be earlier than order_date")
        po.expected_delivery_date = payload.expected_delivery_date

    if payload.notes is not None:
        po.notes = payload.notes

    if payload.items is not None:
        new_items, total_amount = _build_po_items(db, payload.items)
        po.items.clear()
        db.flush()
        po.items.extend(new_items)
        po.total_amount = total_amount

    db.commit()
    return get_purchase_order_by_id(db, po.id)


def approve_purchase_order(
    db: Session,
    po_id: int,
    approved_by_id: int,
) -> PurchaseOrder:
    """Transition a Purchase Order from DRAFT to APPROVED so goods can be received."""
    po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == po_id).with_for_update())
    if po is None:
        raise NotFoundError(f"Purchase order with id {po_id} was not found")

    if po.status != PurchaseOrderStatus.DRAFT.value:
        raise BusinessRuleError(
            f"Only DRAFT purchase orders can be approved (current status: {po.status})"
        )

    po.status = PurchaseOrderStatus.APPROVED.value
    po.approved_by_id = approved_by_id
    po.approved_at = datetime.now(UTC)
    db.commit()
    return get_purchase_order_by_id(db, po.id)


def cancel_purchase_order(db: Session, po_id: int) -> PurchaseOrder:
    """Cancel a DRAFT or APPROVED purchase order before any goods are received."""
    po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == po_id).with_for_update())
    if po is None:
        raise NotFoundError(f"Purchase order with id {po_id} was not found")

    if po.status not in (
        PurchaseOrderStatus.DRAFT.value,
        PurchaseOrderStatus.APPROVED.value,
    ):
        raise BusinessRuleError(
            f"Cannot cancel purchase order in status '{po.status}'"
        )

    po.status = PurchaseOrderStatus.CANCELLED.value
    db.commit()
    return get_purchase_order_by_id(db, po.id)
