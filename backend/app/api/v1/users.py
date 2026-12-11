"""User and role management API routes with RBAC authorization."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    PaginationParams,
    get_current_user,
    get_pagination_params,
    require_roles,
)
from app.core.constants import RoleName
from app.core.exceptions import ForbiddenError
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationMeta
from app.schemas.user import RoleResponse, UserCreate, UserResponse, UserUpdate
from app.services import user_service

router = APIRouter(tags=["Users & Roles"])


@router.get(
    "/roles",
    response_model=list[RoleResponse],
    summary="List all available RBAC roles",
)
def list_roles(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[RoleResponse]:
    """Return all defined SmartFactory ERP roles."""
    roles = user_service.list_roles(db)
    return [RoleResponse.model_validate(role) for role in roles]


@router.get(
    "/users",
    response_model=PaginatedResponse[UserResponse],
    summary="List users with pagination and filtering (Admin only)",
    responses={403: {"model": ErrorResponse, "description": "Admin role required"}},
)
def list_users(
    pagination: PaginationParams = Depends(get_pagination_params),
    role: RoleName | None = Query(default=None, description="Filter by exact role name"),
    is_active: bool | None = Query(default=None, description="Filter by active status"),
    search: str | None = Query(
        default=None,
        min_length=1,
        max_length=100,
        description="Search by email, username, or full name",
    ),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.ADMIN)),
) -> PaginatedResponse[UserResponse]:
    """Return a paginated, filtered list of ERP users."""
    users, total, total_pages = user_service.list_users(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        role_name=role.value if role else None,
        is_active=is_active,
        search=search,
    )
    return PaginatedResponse[UserResponse](
        items=[UserResponse.model_validate(user) for user in users],
        meta=PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user (Admin only)",
    responses={
        403: {"model": ErrorResponse, "description": "Admin role required"},
        409: {"model": ErrorResponse, "description": "Duplicate email or username"},
    },
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(RoleName.ADMIN)),
) -> UserResponse:
    """Create an ERP user with a specific RBAC role."""
    user = user_service.create_user(db, payload)
    return UserResponse.model_validate(user)


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get user details (Admin or self)",
    responses={
        403: {"model": ErrorResponse, "description": "Forbidden"},
        404: {"model": ErrorResponse, "description": "User not found"},
    },
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Fetch a single user profile. Non-admins may only view their own profile."""
    if current_user.role.name != RoleName.ADMIN.value and current_user.id != user_id:
        raise ForbiddenError("You can only view your own user profile")
    user = user_service.get_user_by_id(db, user_id)
    return UserResponse.model_validate(user)


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Update user profile, role, or status (Admin only)",
    responses={
        403: {"model": ErrorResponse, "description": "Admin role required"},
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Business rule violation"},
    },
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
) -> UserResponse:
    """Update a user's full name, role, or active status."""
    user = user_service.update_user(
        db=db,
        user_id=user_id,
        payload=payload,
        acting_admin_id=admin_user.id,
    )
    return UserResponse.model_validate(user)


@router.delete(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Deactivate user account (Admin only)",
    responses={
        403: {"model": ErrorResponse, "description": "Admin role required"},
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Cannot deactivate self or last Admin"},
    },
)
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
) -> UserResponse:
    """Soft-deactivate a user account so historical audit trails remain intact."""
    user = user_service.deactivate_user(
        db=db,
        user_id=user_id,
        acting_admin_id=admin_user.id,
    )
    return UserResponse.model_validate(user)
