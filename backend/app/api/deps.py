"""Reusable FastAPI dependencies for authentication, RBAC, and pagination."""

from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Query
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import RoleName
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.services.user_service import get_user_by_id

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login",
    auto_error=False,
)


@dataclass(frozen=True)
class PaginationParams:
    """Validated query parameters for paginated list endpoints."""

    page: int
    page_size: int


def get_pagination_params(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page (1-100)"),
) -> PaginationParams:
    """Parse and validate pagination query parameters."""
    return PaginationParams(page=page, page_size=page_size)


def _resolve_user_from_token(db: Session, token: str) -> User:
    """Decode access JWT and load active user."""
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except (ValueError, TypeError) as exc:
        raise UnauthorizedError("Could not validate authentication credentials") from exc

    try:
        user = get_user_by_id(db, user_id)
    except NotFoundError as exc:
        raise UnauthorizedError("Authenticated user no longer exists") from exc

    if not user.is_active:
        raise ForbiddenError("User account is inactive")

    return user


def get_current_user(
    db: Session = Depends(get_db),
    token: str | None = Depends(oauth2_scheme),
) -> User:
    """Require a valid bearer JWT and return the active user."""
    if not token:
        raise UnauthorizedError("Authentication credentials were not provided")
    return _resolve_user_from_token(db, token)


def get_optional_current_user(
    db: Session = Depends(get_db),
    token: str | None = Depends(oauth2_scheme),
) -> User | None:
    """Return the authenticated user if a bearer token is supplied, otherwise None."""
    if not token:
        return None
    return _resolve_user_from_token(db, token)


def require_roles(*allowed_roles: RoleName) -> Callable[[User], User]:
    """Build a FastAPI dependency enforcing that the user holds one of the allowed roles."""
    allowed_values = {role.value for role in allowed_roles}

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name not in allowed_values:
            raise ForbiddenError(
                f"Access denied. Required role(s): {', '.join(sorted(allowed_values))}"
            )
        return current_user

    return _role_checker
