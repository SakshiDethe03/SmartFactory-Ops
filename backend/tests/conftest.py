"""Pytest fixtures providing isolated database sessions and authenticated clients."""

import os
from collections.abc import Callable, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.constants import RoleName
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.seed import seed_roles
from app.db.session import get_db
from app.main import app
from app.models.user import User

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """Create a fresh database schema and session for each test."""
    is_sqlite = TEST_DATABASE_URL.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine_kwargs = {"poolclass": StaticPool} if TEST_DATABASE_URL == "sqlite:///:memory:" else {}

    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args=connect_args,
        **engine_kwargs,
    )

    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        class_=Session,
    )

    session = TestingSessionLocal()
    seed_roles(session)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient backed by the isolated test database session."""

    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def user_factory(db_session: Session) -> Callable[..., User]:
    """Factory fixture to create persisted ERP users with any role."""
    roles = seed_roles(db_session)

    def _create_user(
        *,
        email: str,
        username: str,
        full_name: str = "Test User",
        password: str = "StrongPass123!",
        role_name: RoleName = RoleName.INVENTORY_MANAGER,
        is_active: bool = True,
    ) -> User:
        user = User(
            email=email.lower(),
            username=username,
            full_name=full_name,
            hashed_password=hash_password(password),
            role_id=roles[role_name.value].id,
            is_active=is_active,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _create_user


@pytest.fixture
def auth_headers_for() -> Callable[[User], dict[str, str]]:
    """Return Authorization Bearer headers for a given User."""

    def _headers(user: User) -> dict[str, str]:
        token = create_access_token(subject=user.id, role=user.role.name)
        return {"Authorization": f"Bearer {token}"}

    return _headers
