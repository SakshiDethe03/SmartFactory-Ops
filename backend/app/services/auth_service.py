"""Authentication business service."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.constants import RoleName
from app.core.exceptions import BusinessRuleError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import RegisterRequest, TokenResponse
from app.schemas.user import UserCreate, UserResponse
from app.services.user_service import create_user, get_user_by_id


def authenticate_user(db: Session, identifier: str, password: str) -> User:
    """Validate email/username + password and verify the account is active."""
    normalized = identifier.strip().lower()
    user = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(
            or_(
                User.email == normalized,
                func.lower(User.username) == normalized,
            )
        )
    )
    if user is None or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Invalid username/email or password")

    if not user.is_active:
        raise ForbiddenError("User account is inactive")

    return user


def build_token_response(user: User) -> TokenResponse:
    """Create access and refresh JWT tokens for an authenticated user."""
    access_token = create_access_token(subject=user.id, role=user.role.name)
    refresh_token = create_refresh_token(subject=user.id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


def register_user(
    db: Session,
    payload: RegisterRequest,
    current_user: User | None,
) -> User:
    """Register a user.

    Bootstraps the very first user as Admin when the users table is empty.
    Once at least one user exists, only an authenticated Admin can register new users.
    """
    existing_user_count = int(db.scalar(select(func.count(User.id))) or 0)

    if existing_user_count == 0:
        assigned_role = RoleName.ADMIN
    else:
        if current_user is None:
            raise UnauthorizedError(
                "Authentication as Admin is required to register additional users"
            )
        if current_user.role.name != RoleName.ADMIN.value:
            raise ForbiddenError("Only Admin users can register new accounts")
        assigned_role = payload.role_name or RoleName.INVENTORY_MANAGER

    return create_user(
        db,
        UserCreate(
            email=payload.email,
            username=payload.username,
            full_name=payload.full_name,
            password=payload.password,
            role_name=assigned_role,
            is_active=True,
        ),
    )


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    """Issue a new token bundle from a valid refresh JWT."""
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
        user_id = int(payload["sub"])
        user = get_user_by_id(db, user_id)
    except (ValueError, TypeError, NotFoundError) as exc:
        raise UnauthorizedError("Invalid or expired refresh token") from exc

    if not user.is_active:
        raise ForbiddenError("User account is inactive")

    return build_token_response(user)


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    """Update the authenticated user's password after verifying current credentials."""
    if not verify_password(current_password, user.hashed_password):
        raise UnauthorizedError("Current password is incorrect")

    if current_password == new_password:
        raise BusinessRuleError("New password must differ from current password")

    user.hashed_password = hash_password(new_password)
    db.commit()
