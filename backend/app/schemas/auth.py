"""Pydantic schemas for authentication endpoints."""

from pydantic import BaseModel, EmailStr, Field

from app.core.constants import RoleName
from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    """JSON login payload accepting email or username."""

    identifier: str = Field(..., min_length=3, max_length=255, description="Email address or username")
    password: str = Field(..., min_length=1, max_length=128)


class RegisterRequest(BaseModel):
    """User registration payload."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    role_name: RoleName | None = Field(
        default=None,
        description="Assigned role. Ignored during initial Admin bootstrap; required or defaults to Inventory Manager when created by an Admin.",
    )


class RefreshTokenRequest(BaseModel):
    """Payload to exchange a refresh token for a new access token."""

    refresh_token: str = Field(..., min_length=10)


class ChangePasswordRequest(BaseModel):
    """Payload for changing the authenticated user's password."""

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class TokenResponse(BaseModel):
    """JWT token bundle returned upon successful authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class MessageResponse(BaseModel):
    """Simple confirmation message response."""

    message: str
