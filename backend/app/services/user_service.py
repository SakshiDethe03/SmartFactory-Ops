"""User and role management business service."""

from math import ceil

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.constants import RoleName
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.db.seed import seed_roles
from app.models.user import Role, User
from app.schemas.user import UserCreate, UserUpdate


def list_roles(db: Session) -> list[Role]:
    """Return all RBAC roles ordered by id, seeding defaults if empty."""
    roles = list(db.scalars(select(Role).order_by(Role.id)).all())
    if not roles:
        seed_roles(db)
        roles = list(db.scalars(select(Role).order_by(Role.id)).all())
    return roles


def get_role_by_name(db: Session, role_name: str) -> Role:
    """Fetch a role by exact name, seeding standard roles if table is empty."""
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        seed_roles(db)
        role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        raise NotFoundError(f"Role '{role_name}' does not exist")
    return role


def get_user_by_id(db: Session, user_id: int) -> User:
    """Fetch a user by primary key or raise NotFoundError."""
    user = db.scalar(
        select(User).options(joinedload(User.role)).where(User.id == user_id)
    )
    if user is None:
        raise NotFoundError(f"User with id {user_id} was not found")
    return user


def list_users(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    role_name: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
) -> tuple[list[User], int, int]:
    """Return paginated and filtered users along with total count and page count."""
    query = select(User).options(joinedload(User.role)).join(User.role)
    count_query = select(func.count(User.id)).join(User.role)

    filters = []
    if role_name is not None:
        filters.append(Role.name == role_name)
    if is_active is not None:
        filters.append(User.is_active == is_active)
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                User.email.ilike(pattern),
                User.username.ilike(pattern),
                User.full_name.ilike(pattern),
            )
        )

    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)

    total = int(db.scalar(count_query) or 0)
    total_pages = ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size

    users = list(
        db.scalars(
            query.order_by(User.id.asc()).offset(offset).limit(page_size)
        ).all()
    )
    return users, total, total_pages


def _ensure_unique_user_fields(db: Session, email: str, username: str) -> None:
    """Ensure email and username are not already taken."""
    normalized_email = email.strip().lower()
    normalized_username = username.strip()

    existing_email = db.scalar(select(User.id).where(User.email == normalized_email))
    if existing_email is not None:
        raise ConflictError(f"A user with email '{normalized_email}' already exists")

    existing_username = db.scalar(
        select(User.id).where(func.lower(User.username) == normalized_username.lower())
    )
    if existing_username is not None:
        raise ConflictError(f"A user with username '{normalized_username}' already exists")


def create_user(db: Session, payload: UserCreate) -> User:
    """Create a new user with a hashed password and assigned role."""
    normalized_email = payload.email.strip().lower()
    normalized_username = payload.username.strip()
    _ensure_unique_user_fields(db, normalized_email, normalized_username)

    role = get_role_by_name(db, payload.role_name.value)
    user = User(
        email=normalized_email,
        username=normalized_username,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return get_user_by_id(db, user.id)


def _count_other_active_admins(db: Session, exclude_user_id: int) -> int:
    """Count active Admin users excluding a specific user id."""
    count = db.scalar(
        select(func.count(User.id))
        .join(User.role)
        .where(
            Role.name == RoleName.ADMIN.value,
            User.is_active.is_(True),
            User.id != exclude_user_id,
        )
    )
    return int(count or 0)


def update_user(
    db: Session,
    user_id: int,
    payload: UserUpdate,
    acting_admin_id: int,
) -> User:
    """Update a user's profile, role, or activation status."""
    user = get_user_by_id(db, user_id)

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()

    if payload.is_active is False and user.id == acting_admin_id:
        raise BusinessRuleError("Administrators cannot deactivate their own account")

    target_role_name = payload.role_name.value if payload.role_name is not None else user.role.name
    target_active = payload.is_active if payload.is_active is not None else user.is_active

    if user.role.name == RoleName.ADMIN.value and (
        target_role_name != RoleName.ADMIN.value or not target_active
    ):
        if _count_other_active_admins(db, user.id) == 0:
            raise BusinessRuleError("At least one active Admin user must remain in the system")

    if payload.role_name is not None:
        role = get_role_by_name(db, payload.role_name.value)
        user.role_id = role.id

    if payload.is_active is not None:
        user.is_active = payload.is_active

    db.commit()
    db.refresh(user)
    return get_user_by_id(db, user.id)


def deactivate_user(db: Session, user_id: int, acting_admin_id: int) -> User:
    """Soft-deactivate a user account while preserving audit history."""
    return update_user(
        db=db,
        user_id=user_id,
        payload=UserUpdate(is_active=False),
        acting_admin_id=acting_admin_id,
    )
