"""User schemas."""

from __future__ import annotations

from pydantic import EmailStr, Field

from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse
from app.schemas.role import RoleRead


class UserBase(ORMBaseModel):
    email: EmailStr
    full_name: str | None = Field(default=None, max_length=255)
    is_active: bool = True
    is_superuser: bool = False


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    role_ids: list[str] = Field(default_factory=list)


class UserUpdate(ORMBaseModel):
    full_name: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None
    is_superuser: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role_ids: list[str] | None = None


class UserRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, UserBase):
    roles: list[RoleRead] = Field(default_factory=list)


class UserList(PaginatedResponse[UserRead]):
    pass