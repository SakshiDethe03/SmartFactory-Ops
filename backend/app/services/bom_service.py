"""Bill of Materials (BOM) business service."""

from decimal import Decimal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.models.bom import BOM, BOMItem
from app.models.raw_material import RawMaterial
from app.schemas.bom import BOMCreate, BOMItemCreate, BOMItemResponse, BOMResponse, BOMUpdate
from app.services.inventory_service import get_product_by_id
from app.services.pagination import paginate_scalars


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"))


def serialize_bom(bom: BOM) -> BOMResponse:
    """Serialize a BOM ORM object with product and raw material details."""
    items_resp = [
        BOMItemResponse(
            id=item.id,
            raw_material_id=item.raw_material_id,
            raw_material_sku=item.raw_material.sku,
            raw_material_name=item.raw_material.name,
            unit_of_measure=item.raw_material.unit_of_measure,
            quantity_per_unit=item.quantity_per_unit,
            notes=item.notes,
        )
        for item in bom.items
    ]
    return BOMResponse(
        id=bom.id,
        product_id=bom.product_id,
        product_sku=bom.product.sku,
        product_name=bom.product.name,
        version=bom.version,
        name=bom.name,
        is_active=bom.is_active,
        notes=bom.notes,
        created_by_id=bom.created_by_id,
        items=items_resp,
        created_at=bom.created_at,
        updated_at=bom.updated_at,
    )


def get_bom_by_id(db: Session, bom_id: int) -> BOM:
    """Fetch a BOM with product and component items loaded."""
    bom = db.scalar(
        select(BOM)
        .options(
            selectinload(BOM.product),
            selectinload(BOM.items).selectinload(BOMItem.raw_material),
        )
        .where(BOM.id == bom_id)
    )
    if bom is None:
        raise NotFoundError(f"BOM with id {bom_id} was not found")
    return bom


def list_boms(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    product_id: int | None = None,
    is_active: bool | None = None,
) -> tuple[list[BOM], int, int]:
    """Return paginated and filtered Bills of Materials."""
    query: Select[tuple[BOM]] = (
        select(BOM)
        .options(
            selectinload(BOM.product),
            selectinload(BOM.items).selectinload(BOMItem.raw_material),
        )
        .order_by(BOM.id.desc())
    )
    if product_id is not None:
        query = query.where(BOM.product_id == product_id)
    if is_active is not None:
        query = query.where(BOM.is_active == is_active)
    return paginate_scalars(db, query, page, page_size)


def _build_bom_items(db: Session, item_payloads: list[BOMItemCreate]) -> list[BOMItem]:
    """Validate raw materials and construct BOMItem models."""
    material_ids = [item.raw_material_id for item in item_payloads]
    materials = {
        rm.id: rm
        for rm in db.scalars(select(RawMaterial).where(RawMaterial.id.in_(material_ids))).all()
    }

    items: list[BOMItem] = []
    for payload in item_payloads:
        material = materials.get(payload.raw_material_id)
        if material is None:
            raise NotFoundError(f"Raw material with id {payload.raw_material_id} was not found")
        if not material.is_active:
            raise BusinessRuleError(
                f"Raw material '{material.sku}' is inactive and cannot be used in a BOM"
            )
        items.append(
            BOMItem(
                raw_material_id=material.id,
                quantity_per_unit=_quantize(payload.quantity_per_unit),
                notes=payload.notes,
            )
        )
    return items


def create_bom(db: Session, payload: BOMCreate, created_by_id: int) -> BOM:
    """Create a Bill of Materials for an active finished product."""
    product = get_product_by_id(db, payload.product_id)
    if not product.is_active:
        raise BusinessRuleError(f"Product '{product.sku}' is inactive")

    version = payload.version.strip()
    existing = db.scalar(
        select(BOM.id).where(
            BOM.product_id == product.id,
            func.lower(BOM.version) == version.lower(),
        )
    )
    if existing is not None:
        raise ConflictError(
            f"BOM version '{version}' already exists for product '{product.sku}'"
        )

    items = _build_bom_items(db, payload.items)
    bom = BOM(
        product_id=product.id,
        version=version,
        name=payload.name.strip(),
        is_active=payload.is_active,
        notes=payload.notes,
        created_by_id=created_by_id,
        items=items,
    )
    db.add(bom)
    db.commit()
    return get_bom_by_id(db, bom.id)


def update_bom(db: Session, bom_id: int, payload: BOMUpdate) -> BOM:
    """Update BOM metadata or component lines."""
    bom = get_bom_by_id(db, bom_id)
    if payload.name is not None:
        bom.name = payload.name.strip()
    if payload.is_active is not None:
        bom.is_active = payload.is_active
    if payload.notes is not None:
        bom.notes = payload.notes
    if payload.items is not None:
        new_items = _build_bom_items(db, payload.items)
        bom.items.clear()
        db.flush()
        bom.items.extend(new_items)

    db.commit()
    return get_bom_by_id(db, bom.id)
