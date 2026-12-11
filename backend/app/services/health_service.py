"""Health check service verifying database connectivity."""

from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.schemas.common import HealthResponse


def check_health(db: Session) -> tuple[HealthResponse, bool]:
    """Execute a lightweight DB probe and return health status and readiness flag."""
    db_healthy = False
    try:
        db.execute(text("SELECT 1"))
        db_healthy = True
    except SQLAlchemyError:
        db_healthy = False

    payload = HealthResponse(
        status="healthy" if db_healthy else "degraded",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        database="connected" if db_healthy else "unavailable",
        timestamp=datetime.now(UTC),
    )
    return payload, db_healthy
