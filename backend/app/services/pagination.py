"""Shared SQLAlchemy pagination helper for service list queries."""

from math import ceil
from typing import TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


def paginate_scalars(
    db: Session,
    query: Select[tuple[T]],
    page: int,
    page_size: int,
) -> tuple[list[T], int, int]:
    """Execute a paginated scalar query and return (items, total, total_pages)."""
    count_subquery = query.order_by(None).subquery()
    total = int(db.scalar(select(func.count()).select_from(count_subquery)) or 0)
    total_pages = ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size
    items = list(db.scalars(query.offset(offset).limit(page_size)).all())
    return items, total, total_pages
