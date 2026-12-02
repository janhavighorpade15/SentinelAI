"""System log schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse


class SystemLogBase(ORMBaseModel):
    level: str = Field(max_length=32)
    category: str = Field(max_length=120)
    message: str = Field(max_length=512)
    payload: str | None = None
    request_id: str | None = Field(default=None, max_length=64)
    user_id: UUID | None = None


class SystemLogCreate(SystemLogBase):
    pass


class SystemLogUpdate(ORMBaseModel):
    level: str | None = Field(default=None, max_length=32)
    category: str | None = Field(default=None, max_length=120)
    message: str | None = Field(default=None, max_length=512)
    payload: str | None = None
    request_id: str | None = Field(default=None, max_length=64)
    user_id: UUID | None = None


class SystemLogRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, SystemLogBase):
    pass


class SystemLogList(PaginatedResponse[SystemLogRead]):
    pass