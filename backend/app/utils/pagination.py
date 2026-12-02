"""Reusable pagination helpers."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, Field, PositiveInt

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE


class PaginationParams(BaseModel):
    """Standard pagination request parameters."""

    page: PositiveInt = Field(default=1, ge=1)
    size: PositiveInt = Field(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class PaginationMeta(BaseModel):
    """Metadata returned for paginated collections."""

    page: int
    size: int
    total: int
    total_pages: int


@dataclass(slots=True)
class PaginatedResult:
    """Internal helper for services and repositories."""

    items: list
    meta: PaginationMeta

