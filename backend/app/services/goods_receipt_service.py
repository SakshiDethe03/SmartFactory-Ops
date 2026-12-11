"""Goods Receipt service with atomic PO fulfillment and raw material stock updates."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import (
    InventoryTransactionType,
    PurchaseOrderStatus,
    ReferenceDocumentType,
)
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.goods_receipt import GoodsReceipt, GoodsReceiptItem
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.schemas.goods_receipt import (
    GoodsReceiptCreate,
    GoodsReceiptItemResponse,
    GoodsReceiptResponse,
)
from app.services import inventory_service
from app.services.pagination import paginate_scalars


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"))


def _generate_receipt_number() -> str:
    today = datetime.now(UTC).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"GRN-{today}-{suffix}"


def serialize_goods_receipt(grn: GoodsReceipt) -> GoodsReceiptResponse:
    """Serialize a GoodsReceipt ORM object with line item details."""
    items_resp = [
        GoodsReceiptItemResponse(
            id=item.id,
            purchase_order_item_id=item.purchase_order_item_id,
            raw_material_id=item.raw_material_id,
            raw_material_sku=item.raw_material.sku,
            raw_material_name=item.raw_material.name,
            unit_of_measure=item.raw_material.unit_of_measure,
            quantity_received=item.quantity_received,
            unit_cost=item.unit_cost,
        )
        for item in grn.items
    ]
    return GoodsReceiptResponse(
        id=grn.id,
        receipt_number=grn.receipt_number,
        purchase_order_id=grn.purchase_order_id,
        po_number=grn.purchase_order.po_number,
        received_by_id=grn.received_by_id,
        received_at=grn.received_at,
        idempotency_key=grn.idempotency_key,
        notes=grn.notes,
        items=items_resp,
        created_at=grn.created_at,
        updated_at=grn.updated_at,
    )


def get_goods_receipt_by_id(db: Session, grn_id: int) -> GoodsReceipt:
    """Fetch a Goods Receipt Note by id with PO and item details."""
    grn = db.scalar(
        select(GoodsReceipt)
        .options(
            selectinload(GoodsReceipt.purchase_order),
            selectinload(GoodsReceipt.items).selectinload(GoodsReceiptItem.raw_material),
        )
        .where(GoodsReceipt.id == grn_id)
    )
    if grn is None:
        raise NotFoundError(f"Goods receipt with id {grn_id} was not found")
    return grn


def list_goods_receipts(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    purchase_order_id: int | None = None,
) -> tuple[list[GoodsReceipt], int, int]:
    """Return paginated Goods Receipts optionally filtered by purchase_order_id."""
    query: Select[tuple[GoodsReceipt]] = (
        select(GoodsReceipt)
        .options(
            selectinload(GoodsReceipt.purchase_order),
            selectinload(GoodsReceipt.items).selectinload(GoodsReceiptItem.raw_material),
        )
        .order_by(GoodsReceipt.id.desc())
    )
    if purchase_order_id is not None:
        query = query.where(GoodsReceipt.purchase_order_id == purchase_order_id)
    return paginate_scalars(db, query, page, page_size)


def create_goods_receipt(
    db: Session,
    payload: GoodsReceiptCreate,
    received_by_id: int,
) -> GoodsReceipt:
    """Record a Goods Receipt, update PO fulfillment status, and increment Raw Material inventory.

    Executes inside a single database transaction so partial failures roll back completely.
    """
    if payload.idempotency_key:
        existing_key = db.scalar(
            select(GoodsReceipt.id).where(
                GoodsReceipt.idempotency_key == payload.idempotency_key
            )
        )
        if existing_key is not None:
            raise ConflictError(
                f"Duplicate goods receipt prevented for idempotency_key '{payload.idempotency_key}'"
            )

    receipt_number = (
        payload.receipt_number.strip().upper()
        if payload.receipt_number
        else _generate_receipt_number()
    )
    existing_number = db.scalar(
        select(GoodsReceipt.id).where(func.upper(GoodsReceipt.receipt_number) == receipt_number)
    )
    if existing_number is not None:
        raise ConflictError(f"Goods receipt '{receipt_number}' already exists")

    po = db.scalar(
        select(PurchaseOrder)
        .options(selectinload(PurchaseOrder.items))
        .where(PurchaseOrder.id == payload.purchase_order_id)
        .with_for_update()
    )
    if po is None:
        raise NotFoundError(f"Purchase order with id {payload.purchase_order_id} was not found")

    if po.status not in (
        PurchaseOrderStatus.APPROVED.value,
        PurchaseOrderStatus.PARTIALLY_RECEIVED.value,
    ):
        raise BusinessRuleError(
            f"Goods can only be received for APPROVED or PARTIALLY_RECEIVED purchase orders "
            f"(current status: {po.status})"
        )

    po_items_by_id: dict[int, PurchaseOrderItem] = {item.id: item for item in po.items}

    grn = GoodsReceipt(
        receipt_number=receipt_number,
        purchase_order_id=po.id,
        received_by_id=received_by_id,
        idempotency_key=payload.idempotency_key,
        notes=payload.notes,
    )
    db.add(grn)
    db.flush()

    for line in payload.items:
        po_item = po_items_by_id.get(line.purchase_order_item_id)
        if po_item is None:
            raise BusinessRuleError(
                f"Purchase order item {line.purchase_order_item_id} does not belong to PO '{po.po_number}'"
            )

        qty_to_receive = _quantize(line.quantity_received)
        remaining = _quantize(Decimal(po_item.quantity_ordered) - Decimal(po_item.quantity_received))
        if qty_to_receive > remaining:
            raise BusinessRuleError(
                f"Cannot receive {qty_to_receive} for PO item {po_item.id}: "
                f"only {remaining} remaining out of {po_item.quantity_ordered}"
            )

        po_item.quantity_received = _quantize(Decimal(po_item.quantity_received) + qty_to_receive)

        grn_item = GoodsReceiptItem(
            goods_receipt_id=grn.id,
            purchase_order_item_id=po_item.id,
            raw_material_id=po_item.raw_material_id,
            quantity_received=qty_to_receive,
            unit_cost=po_item.unit_price,
        )
        db.add(grn_item)

        inventory_service.record_raw_material_movement(
            db,
            raw_material_id=po_item.raw_material_id,
            transaction_type=InventoryTransactionType.RECEIPT,
            delta_sign=1,
            quantity=qty_to_receive,
            reference_type=ReferenceDocumentType.GOODS_RECEIPT,
            reference_id=grn.id,
            performed_by_id=received_by_id,
            idempotency_key=f"GRN-{grn.id}-POITEM-{po_item.id}",
            notes=f"Goods receipt {grn.receipt_number} for PO {po.po_number}",
            commit=False,
        )

    all_received = all(
        _quantize(Decimal(item.quantity_received)) >= _quantize(Decimal(item.quantity_ordered))
        for item in po.items
    )
    po.status = (
        PurchaseOrderStatus.RECEIVED.value
        if all_received
        else PurchaseOrderStatus.PARTIALLY_RECEIVED.value
    )

    db.commit()
    return get_goods_receipt_by_id(db, grn.id)
