"""Supplier management business service."""

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.supplier import Supplier
from app.schemas.supplier import SupplierCreate, SupplierUpdate
from app.services.pagination import paginate_scalars


def get_supplier_by_id(db: Session, supplier_id: int) -> Supplier:
    """Fetch a supplier by primary key or raise NotFoundError."""
    supplier = db.scalar(select(Supplier).where(Supplier.id == supplier_id))
    if supplier is None:
        raise NotFoundError(f"Supplier with id {supplier_id} was not found")
    return supplier


def list_suppliers(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    is_active: bool | None = None,
    search: str | None = None,
) -> tuple[list[Supplier], int, int]:
    """Return paginated and filtered suppliers."""
    query: Select[tuple[Supplier]] = select(Supplier).order_by(Supplier.id.asc())
    if is_active is not None:
        query = query.where(Supplier.is_active == is_active)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                Supplier.code.ilike(pattern),
                Supplier.name.ilike(pattern),
                Supplier.contact_person.ilike(pattern),
                Supplier.email.ilike(pattern),
            )
        )
    return paginate_scalars(db, query, page, page_size)


def create_supplier(db: Session, payload: SupplierCreate) -> Supplier:
    """Create a new supplier with a unique supplier code."""
    normalized_code = payload.code.strip().upper()
    existing = db.scalar(
        select(Supplier.id).where(func.upper(Supplier.code) == normalized_code)
    )
    if existing is not None:
        raise ConflictError(f"Supplier with code '{normalized_code}' already exists")

    supplier = Supplier(
        code=normalized_code,
        name=payload.name.strip(),
        contact_person=payload.contact_person.strip() if payload.contact_person else None,
        email=payload.email.strip().lower() if payload.email else None,
        phone=payload.phone.strip() if payload.phone else None,
        address=payload.address,
        payment_terms=payload.payment_terms.strip() if payload.payment_terms else None,
        lead_time_days=payload.lead_time_days,
        is_active=payload.is_active,
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


def update_supplier(
    db: Session,
    supplier_id: int,
    payload: SupplierUpdate,
) -> Supplier:
    """Update supplier details."""
    supplier = get_supplier_by_id(db, supplier_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "email" and isinstance(value, str):
            value = value.strip().lower()
        elif isinstance(value, str):
            value = value.strip()
        setattr(supplier, field, value)
    db.commit()
    db.refresh(supplier)
    return supplier
