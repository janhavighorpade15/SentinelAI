"""Role schemas."""

from __future__ import annotations

from pydantic import Field

from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse


class RoleBase(ORMBaseModel):
    name: str = Field(max_length=80)
    description: str | None = Field(default=None, max_length=255)


class RoleCreate(RoleBase):
    pass


class RoleUpdate(ORMBaseModel):
    name: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=255)


class RoleRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, RoleBase):
    pass


class RoleList(PaginatedResponse[RoleRead]):
    pass