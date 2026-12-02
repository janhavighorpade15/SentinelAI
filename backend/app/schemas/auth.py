"""Authentication schemas."""

from __future__ import annotations

from pydantic import EmailStr, Field

from app.schemas.common import ORMBaseModel
from app.schemas.user import UserRead


class LoginRequest(ORMBaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RefreshRequest(ORMBaseModel):
    refresh_token: str


class LogoutRequest(ORMBaseModel):
    access_token: str | None = None
    refresh_token: str | None = None


class TokenPair(ORMBaseModel):
    token_type: str = "bearer"
    access_token: str
    refresh_token: str
    expires_in: int


class AuthResponse(TokenPair):
    user: UserRead