"""Camera repository."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.camera import Camera
from app.repositories.base import AsyncRepository


class CameraRepository(AsyncRepository[Camera]):
    def __init__(self) -> None:
        super().__init__(Camera)

    async def get_by_camera_code(self, session: AsyncSession, camera_code: str) -> Camera | None:
        return await self.get_by_field(session, "camera_code", camera_code)

    async def get_by_ip_address(self, session: AsyncSession, ip_address: str) -> Camera | None:
        return await self.get_by_field(session, "ip_address", ip_address)

    async def get_by_rtsp_url(self, session: AsyncSession, rtsp_url: str) -> Camera | None:
        return await self.get_by_field(session, "rtsp_url", rtsp_url)

    async def list(
        self,
        session: AsyncSession,
        *,
        filters: Mapping[str, Any] | None = None,
        page: int = 1,
        size: int = 20,
        order_by: str = "-created_at",
        include_deleted: bool = False,
        search: str | None = None,
    ) -> tuple[list[Camera], int]:
        statement = select(Camera)
        count_statement = select(func.count()).select_from(Camera)

        if not include_deleted:
            statement = statement.where(Camera.is_deleted.is_(False))
            count_statement = count_statement.where(Camera.is_deleted.is_(False))

        if filters:
            for key, value in filters.items():
                if value is None or not hasattr(Camera, key):
                    continue
                statement = statement.where(getattr(Camera, key) == value)
                count_statement = count_statement.where(getattr(Camera, key) == value)

        if search:
            pattern = f"%{search.strip()}%"
            searchable_fields = [
                Camera.camera_code,
                Camera.name,
                Camera.location,
                Camera.building,
                Camera.department,
                Camera.manufacturer,
                Camera.model,
                Camera.ip_address,
                Camera.group_name,
            ]
            search_clauses = [field.ilike(pattern) for field in searchable_fields]
            statement = statement.where(or_(*search_clauses))
            count_statement = count_statement.where(or_(*search_clauses))

        sort_field_name = order_by[1:] if order_by.startswith(("-", "+")) else order_by
        if hasattr(Camera, sort_field_name):
            sort_field = getattr(Camera, sort_field_name)
            statement = statement.order_by(sort_field.desc() if order_by.startswith("-") else sort_field.asc())

        statement = statement.offset((page - 1) * size).limit(size)
        items = (await session.execute(statement)).scalars().all()
        total = int((await session.execute(count_statement)).scalar_one())
        return items, total

    async def exists_by_camera_code(self, session: AsyncSession, camera_code: str, *, exclude_id: UUID | None = None) -> bool:
        statement = select(func.count()).select_from(Camera).where(Camera.camera_code == camera_code)
        if exclude_id is not None:
            statement = statement.where(Camera.id != exclude_id)
        result = await session.execute(statement)
        return result.scalar_one() > 0

    async def exists_by_ip_address(self, session: AsyncSession, ip_address: str, *, exclude_id: UUID | None = None) -> bool:
        statement = select(func.count()).select_from(Camera).where(Camera.ip_address == ip_address)
        if exclude_id is not None:
            statement = statement.where(Camera.id != exclude_id)
        result = await session.execute(statement)
        return result.scalar_one() > 0

    async def exists_by_rtsp_url(self, session: AsyncSession, rtsp_url: str, *, exclude_id: UUID | None = None) -> bool:
        statement = select(func.count()).select_from(Camera).where(Camera.rtsp_url == rtsp_url)
        if exclude_id is not None:
            statement = statement.where(Camera.id != exclude_id)
        result = await session.execute(statement)
        return result.scalar_one() > 0