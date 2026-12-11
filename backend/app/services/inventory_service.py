"""Inventory management and immutable stock ledger service."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.constants import (
    InventoryItemType,
    InventoryTransactionType,
    ReferenceDocumentType,
)
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.inventory_transaction import InventoryTransaction
from app.models.product import Product
from app.models.raw_material import RawMaterial
from app.schemas.inventory import (
    AdjustmentDirection,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    RawMaterialCreate,
    RawMaterialResponse,
    RawMaterialUpdate,
    StockAdjustmentRequest,
)
from app.services.pagination import paginate_scalars


def _quantize(value: Decimal) -> Decimal:
    """Normalize decimal precision to 4 decimal places matching DB Numeric(14, 4)."""
    return value.quantize(Decimal("0.0001"))


def serialize_raw_material(material: RawMaterial) -> RawMaterialResponse:
    """Serialize a RawMaterial ORM model with computed low-stock flag."""
    resp = RawMaterialResponse.model_validate(material)
    resp.is_low_stock = material.current_stock <= material.reorder_level
    return resp


def serialize_product(product: Product) -> ProductResponse:
    """Serialize a Product ORM model with computed low-stock flag."""
    resp = ProductResponse.model_validate(product)
    resp.is_low_stock = product.current_stock <= product.minimum_stock_level
    return resp


def _apply_stock_movement(
    db: Session,
    *,
    item_type: InventoryItemType,
    item_id: int,
    transaction_type: InventoryTransactionType,
    delta_sign: int,
    quantity: Decimal,
    reference_type: ReferenceDocumentType | str | None,
    reference_id: int | None,
    performed_by_id: int | None,
    idempotency_key: str | None = None,
    notes: str | None = None,
    require_active: bool = True,
    commit: bool = False,
) -> InventoryTransaction:
    """Atomically lock an inventory item, validate stock invariants, update balance, and log ledger."""
    if delta_sign not in (1, -1):
        raise ValueError("delta_sign must be 1 or -1")

    qty = _quantize(quantity)
    if qty <= Decimal("0"):
        raise BusinessRuleError("Stock movement quantity must be greater than zero")

    if idempotency_key:
        existing_tx = db.scalar(
            select(InventoryTransaction.id).where(
                InventoryTransaction.idempotency_key == idempotency_key
            )
        )
        if existing_tx is not None:
            raise ConflictError(
                f"Duplicate inventory movement prevented for idempotency_key '{idempotency_key}'"
            )

    if item_type == InventoryItemType.RAW_MATERIAL:
        item = db.scalar(
            select(RawMaterial).where(RawMaterial.id == item_id).with_for_update()
        )
        label = "Raw material"
    else:
        item = db.scalar(
            select(Product).where(Product.id == item_id).with_for_update()
        )
        label = "Product"

    if item is None:
        raise NotFoundError(f"{label} with id {item_id} was not found")

    if require_active and not item.is_active:
        raise BusinessRuleError(f"{label} '{item.sku}' is inactive and cannot move stock")

    qty_before = _quantize(Decimal(item.current_stock))
    qty_after = _quantize(qty_before + (qty * delta_sign))

    if qty_after < Decimal("0"):
        raise BusinessRuleError(
            f"Insufficient stock for {label.lower()} '{item.sku}': "
            f"available {qty_before}, requested deduction {qty}"
        )

    item.current_stock = qty_after

    ref_type_value = (
        reference_type.value
        if isinstance(reference_type, ReferenceDocumentType)
        else reference_type
    )
    tx = InventoryTransaction(
        item_type=item_type.value,
        raw_material_id=item.id if item_type == InventoryItemType.RAW_MATERIAL else None,
        product_id=item.id if item_type == InventoryItemType.FINISHED_PRODUCT else None,
        transaction_type=transaction_type.value,
        quantity=qty,
        quantity_before=qty_before,
        quantity_after=qty_after,
        reference_type=ref_type_value,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        notes=notes,
        performed_by_id=performed_by_id,
    )
    db.add(tx)

    if commit:
        db.commit()
        db.refresh(tx)
    else:
        db.flush()

    return tx


def record_raw_material_movement(
    db: Session,
    *,
    raw_material_id: int,
    transaction_type: InventoryTransactionType,
    delta_sign: int,
    quantity: Decimal,
    reference_type: ReferenceDocumentType | str | None,
    reference_id: int | None,
    performed_by_id: int | None,
    idempotency_key: str | None = None,
    notes: str | None = None,
    require_active: bool = True,
    commit: bool = False,
) -> InventoryTransaction:
    """Record a raw material stock movement and update current_stock atomically."""
    return _apply_stock_movement(
        db,
        item_type=InventoryItemType.RAW_MATERIAL,
        item_id=raw_material_id,
        transaction_type=transaction_type,
        delta_sign=delta_sign,
        quantity=quantity,
        reference_type=reference_type,
        reference_id=reference_id,
        performed_by_id=performed_by_id,
        idempotency_key=idempotency_key,
        notes=notes,
        require_active=require_active,
        commit=commit,
    )


def record_product_movement(
    db: Session,
    *,
    product_id: int,
    transaction_type: InventoryTransactionType,
    delta_sign: int,
    quantity: Decimal,
    reference_type: ReferenceDocumentType | str | None,
    reference_id: int | None,
    performed_by_id: int | None,
    idempotency_key: str | None = None,
    notes: str | None = None,
    require_active: bool = True,
    commit: bool = False,
) -> InventoryTransaction:
    """Record a finished product stock movement and update current_stock atomically."""
    return _apply_stock_movement(
        db,
        item_type=InventoryItemType.FINISHED_PRODUCT,
        item_id=product_id,
        transaction_type=transaction_type,
        delta_sign=delta_sign,
        quantity=quantity,
        reference_type=reference_type,
        reference_id=reference_id,
        performed_by_id=performed_by_id,
        idempotency_key=idempotency_key,
        notes=notes,
        require_active=require_active,
        commit=commit,
    )


# --- Raw Materials ---


def get_raw_material_by_id(db: Session, raw_material_id: int) -> RawMaterial:
    """Fetch a raw material by primary key or raise NotFoundError."""
    material = db.scalar(select(RawMaterial).where(RawMaterial.id == raw_material_id))
    if material is None:
        raise NotFoundError(f"Raw material with id {raw_material_id} was not found")
    return material


def list_raw_materials(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    category: str | None = None,
    is_active: bool | None = None,
    low_stock_only: bool = False,
    search: str | None = None,
) -> tuple[list[RawMaterial], int, int]:
    """Return paginated and filtered raw materials."""
    query: Select[tuple[RawMaterial]] = select(RawMaterial).order_by(RawMaterial.id.asc())
    if category:
        query = query.where(RawMaterial.category == category.strip())
    if is_active is not None:
        query = query.where(RawMaterial.is_active == is_active)
    if low_stock_only:
        query = query.where(RawMaterial.current_stock <= RawMaterial.reorder_level)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                RawMaterial.sku.ilike(pattern),
                RawMaterial.name.ilike(pattern),
                RawMaterial.category.ilike(pattern),
            )
        )
    return paginate_scalars(db, query, page, page_size)


def create_raw_material(
    db: Session,
    payload: RawMaterialCreate,
    performed_by_id: int | None,
) -> RawMaterial:
    """Create a raw material and record an opening ledger transaction if initial_stock > 0."""
    normalized_sku = payload.sku.strip().upper()
    existing = db.scalar(
        select(RawMaterial.id).where(func.upper(RawMaterial.sku) == normalized_sku)
    )
    if existing is not None:
        raise ConflictError(f"Raw material with SKU '{normalized_sku}' already exists")

    material = RawMaterial(
        sku=normalized_sku,
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category.strip() if payload.category else None,
        unit_of_measure=payload.unit_of_measure.strip(),
        current_stock=Decimal("0.0000"),
        reorder_level=_quantize(payload.reorder_level),
        unit_cost=_quantize(payload.unit_cost),
        is_active=payload.is_active,
    )
    db.add(material)
    db.flush()

    if payload.initial_stock > Decimal("0"):
        record_raw_material_movement(
            db,
            raw_material_id=material.id,
            transaction_type=InventoryTransactionType.ADJUSTMENT_IN,
            delta_sign=1,
            quantity=payload.initial_stock,
            reference_type=ReferenceDocumentType.INITIAL_STOCK,
            reference_id=material.id,
            performed_by_id=performed_by_id,
            notes="Opening raw material stock",
            require_active=False,
            commit=False,
        )

    db.commit()
    db.refresh(material)
    return material


def update_raw_material(
    db: Session,
    raw_material_id: int,
    payload: RawMaterialUpdate,
) -> RawMaterial:
    """Update raw material metadata and thresholds."""
    material = get_raw_material_by_id(db, raw_material_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(material, field, value)
    db.commit()
    db.refresh(material)
    return material


def adjust_raw_material_stock(
    db: Session,
    raw_material_id: int,
    payload: StockAdjustmentRequest,
    performed_by_id: int,
) -> InventoryTransaction:
    """Perform a controlled manual stock adjustment on a raw material."""
    if payload.direction == AdjustmentDirection.IN:
        tx_type = InventoryTransactionType.ADJUSTMENT_IN
        sign = 1
    else:
        tx_type = InventoryTransactionType.ADJUSTMENT_OUT
        sign = -1

    return record_raw_material_movement(
        db,
        raw_material_id=raw_material_id,
        transaction_type=tx_type,
        delta_sign=sign,
        quantity=payload.quantity,
        reference_type=ReferenceDocumentType.MANUAL_ADJUSTMENT,
        reference_id=raw_material_id,
        performed_by_id=performed_by_id,
        idempotency_key=payload.idempotency_key,
        notes=payload.notes.strip(),
        commit=True,
    )


# --- Finished Products ---


def get_product_by_id(db: Session, product_id: int) -> Product:
    """Fetch a finished product by primary key or raise NotFoundError."""
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None:
        raise NotFoundError(f"Product with id {product_id} was not found")
    return product


def list_products(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    category: str | None = None,
    is_active: bool | None = None,
    low_stock_only: bool = False,
    search: str | None = None,
) -> tuple[list[Product], int, int]:
    """Return paginated and filtered finished products."""
    query: Select[tuple[Product]] = select(Product).order_by(Product.id.asc())
    if category:
        query = query.where(Product.category == category.strip())
    if is_active is not None:
        query = query.where(Product.is_active == is_active)
    if low_stock_only:
        query = query.where(Product.current_stock <= Product.minimum_stock_level)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                Product.sku.ilike(pattern),
                Product.name.ilike(pattern),
                Product.category.ilike(pattern),
            )
        )
    return paginate_scalars(db, query, page, page_size)


def create_product(
    db: Session,
    payload: ProductCreate,
    performed_by_id: int | None,
) -> Product:
    """Create a finished product and record an opening ledger transaction if initial_stock > 0."""
    normalized_sku = payload.sku.strip().upper()
    existing = db.scalar(
        select(Product.id).where(func.upper(Product.sku) == normalized_sku)
    )
    if existing is not None:
        raise ConflictError(f"Product with SKU '{normalized_sku}' already exists")

    product = Product(
        sku=normalized_sku,
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category.strip() if payload.category else None,
        unit_of_measure=payload.unit_of_measure.strip(),
        current_stock=Decimal("0.0000"),
        minimum_stock_level=_quantize(payload.minimum_stock_level),
        standard_cost=_quantize(payload.standard_cost),
        selling_price=_quantize(payload.selling_price),
        is_active=payload.is_active,
    )
    db.add(product)
    db.flush()

    if payload.initial_stock > Decimal("0"):
        record_product_movement(
            db,
            product_id=product.id,
            transaction_type=InventoryTransactionType.ADJUSTMENT_IN,
            delta_sign=1,
            quantity=payload.initial_stock,
            reference_type=ReferenceDocumentType.INITIAL_STOCK,
            reference_id=product.id,
            performed_by_id=performed_by_id,
            notes="Opening finished product stock",
            require_active=False,
            commit=False,
        )

    db.commit()
    db.refresh(product)
    return product


def update_product(
    db: Session,
    product_id: int,
    payload: ProductUpdate,
) -> Product:
    """Update finished product metadata and pricing."""
    product = get_product_by_id(db, product_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


def adjust_product_stock(
    db: Session,
    product_id: int,
    payload: StockAdjustmentRequest,
    performed_by_id: int,
) -> InventoryTransaction:
    """Perform a controlled manual stock adjustment on a finished product."""
    if payload.direction == AdjustmentDirection.IN:
        tx_type = InventoryTransactionType.ADJUSTMENT_IN
        sign = 1
    else:
        tx_type = InventoryTransactionType.ADJUSTMENT_OUT
        sign = -1

    return record_product_movement(
        db,
        product_id=product_id,
        transaction_type=tx_type,
        delta_sign=sign,
        quantity=payload.quantity,
        reference_type=ReferenceDocumentType.MANUAL_ADJUSTMENT,
        reference_id=product_id,
        performed_by_id=performed_by_id,
        idempotency_key=payload.idempotency_key,
        notes=payload.notes.strip(),
        commit=True,
    )


# --- Inventory Transaction Ledger ---


def list_inventory_transactions(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    item_type: InventoryItemType | None = None,
    raw_material_id: int | None = None,
    product_id: int | None = None,
    transaction_type: InventoryTransactionType | None = None,
    reference_type: str | None = None,
    reference_id: int | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> tuple[list[InventoryTransaction], int, int]:
    """Return paginated, filtered inventory ledger transactions (newest first)."""
    query: Select[tuple[InventoryTransaction]] = select(InventoryTransaction).order_by(
        InventoryTransaction.created_at.desc(),
        InventoryTransaction.id.desc(),
    )
    if item_type is not None:
        query = query.where(InventoryTransaction.item_type == item_type.value)
    if raw_material_id is not None:
        query = query.where(InventoryTransaction.raw_material_id == raw_material_id)
    if product_id is not None:
        query = query.where(InventoryTransaction.product_id == product_id)
    if transaction_type is not None:
        query = query.where(InventoryTransaction.transaction_type == transaction_type.value)
    if reference_type:
        query = query.where(InventoryTransaction.reference_type == reference_type.strip().upper())
    if reference_id is not None:
        query = query.where(InventoryTransaction.reference_id == reference_id)
    if start_date is not None:
        query = query.where(InventoryTransaction.created_at >= start_date)
    if end_date is not None:
        query = query.where(InventoryTransaction.created_at <= end_date)

    return paginate_scalars(db, query, page, page_size)
