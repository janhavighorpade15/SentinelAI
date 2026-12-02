"""Detection repository."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.detection import Detection
from app.repositories.base import AsyncRepository


class DetectionRepository(AsyncRepository[Detection]):
    def __init__(self) -> None:
        super().__init__(Detection)

    async def list(self, session: AsyncSession, *, camera_id=None, zone_id=None, object_type: str | None = None, page: int = 1, size: int = 20, order_by: str = "-received_at") -> tuple[list[Detection], int]:
        statement = select(Detection)
        count_statement = select(func.count()).select_from(Detection)

        conditions = []
        if camera_id is not None:
            conditions.append(Detection.camera_id == camera_id)
        if zone_id is not None:
            conditions.append(Detection.zone_id == zone_id)
        if object_type is not None:
            conditions.append(Detection.object_type == object_type)

        if conditions:
            statement = statement.where(and_(*conditions))
            count_statement = count_statement.where(and_(*conditions))

        sort_field_name = order_by[1:] if order_by.startswith(("-", "+")) else order_by
        if hasattr(Detection, sort_field_name):
            sort_field = getattr(Detection, sort_field_name)
            statement = statement.order_by(sort_field.desc() if order_by.startswith("-") else sort_field.asc())

        statement = statement.offset((page - 1) * size).limit(size)
        items = (await session.execute(statement)).scalars().all()
        total = int((await session.execute(count_statement)).scalar_one())
        return items, total

    async def count_since(self, session: AsyncSession, since: datetime) -> int:
        statement = select(func.count()).select_from(Detection).where(Detection.received_at >= since)
        return int((await session.execute(statement)).scalar_one())

    async def count_today(self, session: AsyncSession) -> int:
        start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        return await self.count_since(session, start_of_day)
