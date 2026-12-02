"""Service primitives."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.core.exceptions import NotFoundError
from app.repositories.base import AsyncRepository
from app.schemas.common import PaginationMeta
from sqlalchemy.ext.asyncio import AsyncSession


class CRUDService:
    def __init__(self, repository: AsyncRepository[Any]) -> None:
        self.repository = repository

    async def get(self, session: AsyncSession, object_id: UUID) -> Any:
        obj = await self.repository.get(session, object_id)
        if obj is None:
            raise NotFoundError(f"{self.repository.model.__name__} not found")
        return obj

    async def list(self, session: AsyncSession, *, filters: Mapping[str, Any] | None = None, page: int = 1, size: int = DEFAULT_PAGE_SIZE, order_by: str = "-created_at") -> tuple[list[Any], PaginationMeta]:
        bounded_size = min(size, MAX_PAGE_SIZE)
        items, total = await self.repository.list(session, filters=filters, page=page, size=bounded_size, order_by=order_by)
        total_pages = max((total + bounded_size - 1) // bounded_size, 1) if total else 1
        return items, PaginationMeta(page=page, size=bounded_size, total=total, total_pages=total_pages)

    async def create(self, session: AsyncSession, payload: Mapping[str, Any]) -> Any:
        return await self.repository.create(session, dict(payload))

    async def update(self, session: AsyncSession, object_id: UUID, payload: Mapping[str, Any]) -> Any:
        obj = await self.get(session, object_id)
        return await self.repository.update(session, obj, dict(payload))

    async def delete(self, session: AsyncSession, object_id: UUID) -> Any:
        obj = await self.get(session, object_id)
        return await self.repository.soft_delete(session, obj)