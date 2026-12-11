"""Shared schemas for pagination, errors, and health checks."""

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorDetail(BaseModel):
    """Structured error object returned by all error responses."""

    code: str
    message: str
    details: Any = None
    path: str | None = None


class ErrorResponse(BaseModel):
    """Consistent top-level error envelope."""

    error: ErrorDetail


class PaginationMeta(BaseModel):
    """Metadata describing a paginated list result."""

    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_pages: int = Field(..., ge=0)


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response envelope."""

    items: list[T]
    meta: PaginationMeta


class HealthResponse(BaseModel):
    """Health check status payload."""

    status: str
    service: str
    version: str
    environment: str
    database: str
    timestamp: datetime
