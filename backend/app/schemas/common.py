"""Common Pydantic schemas used across modules."""

from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ORMBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class MessageResponse(ORMBaseModel):
    message: str


class ErrorResponse(ORMBaseModel):
    detail: str
    code: str | None = None


class PaginationMeta(ORMBaseModel):
    page: int
    size: int
    total: int
    total_pages: int


T = TypeVar("T")


class PaginatedResponse(ORMBaseModel, Generic[T]):
    items: list[T]
    meta: PaginationMeta


class UUIDResponse(ORMBaseModel):
    id: UUID


class TimestampResponse(ORMBaseModel):
    created_at: datetime
    updated_at: datetime


class SoftDeleteResponse(ORMBaseModel):
    is_deleted: bool
    deleted_at: datetime | None = None