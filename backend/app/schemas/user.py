"""Pydantic schemas for roles and user management."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.constants import RoleName


class RoleResponse(BaseModel):
    """Public representation of an RBAC role."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None


class UserBase(BaseModel):
    """Shared user attributes."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(..., min_length=2, max_length=120)


class UserCreate(UserBase):
    """Admin payload for creating a new user."""

    password: str = Field(..., min_length=8, max_length=128)
    role_name: RoleName = RoleName.INVENTORY_MANAGER
    is_active: bool = True


class UserUpdate(BaseModel):
    """Admin payload for updating an existing user."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    role_name: RoleName | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    """Public user representation returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    username: str
    full_name: str
    is_active: bool
    role: RoleResponse
    created_at: datetime
    updated_at: datetime
