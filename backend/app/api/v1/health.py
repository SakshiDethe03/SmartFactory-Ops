"""Health check endpoint."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import HealthResponse
from app.services.health_service import check_health

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service and database health check",
    responses={
        200: {"description": "Service and database are healthy"},
        503: {"description": "Database connectivity check failed"},
    },
)
def health_check(
    response: Response,
    db: Session = Depends(get_db),
) -> HealthResponse:
    """Verify API readiness and PostgreSQL database connectivity."""
    payload, db_healthy = check_health(db)
    if not db_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return payload
