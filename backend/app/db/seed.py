"""Idempotent database seeding helpers for roles and optional initial admin."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import ROLE_DESCRIPTIONS, RoleName
from app.core.security import hash_password
from app.models.user import Role, User


def seed_roles(db: Session) -> dict[str, Role]:
    """Ensure all standard SmartFactory ERP roles exist in the database."""
    existing_roles = {
        role.name: role for role in db.scalars(select(Role)).all()
    }
    created = False
    for role_name in RoleName:
        if role_name.value not in existing_roles:
            role = Role(
                name=role_name.value,
                description=ROLE_DESCRIPTIONS[role_name],
            )
            db.add(role)
            existing_roles[role_name.value] = role
            created = True
    if created:
        db.commit()
        for role in existing_roles.values():
            db.refresh(role)
    return existing_roles


def seed_initial_admin(db: Session) -> User | None:
    """Create initial Admin user from environment settings if no Admin exists yet."""
    if not settings.FIRST_ADMIN_EMAIL or not settings.FIRST_ADMIN_PASSWORD:
        return None

    roles = seed_roles(db)
    admin_role = roles[RoleName.ADMIN.value]

    existing = db.scalar(
        select(User).where(User.email == settings.FIRST_ADMIN_EMAIL.lower())
    )
    if existing:
        return existing

    admin_user = User(
        email=settings.FIRST_ADMIN_EMAIL.lower(),
        username="admin",
        full_name=settings.FIRST_ADMIN_FULL_NAME,
        hashed_password=hash_password(settings.FIRST_ADMIN_PASSWORD),
        role_id=admin_role.id,
        is_active=True,
    )
    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)
    return admin_user


def run_seed() -> None:
    """Seed standard roles and optional initial admin user using SessionLocal."""
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        seed_roles(db)
        seed_initial_admin(db)


if __name__ == "__main__":
    run_seed()

