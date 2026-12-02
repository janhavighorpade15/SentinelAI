"""AI worker repository."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_worker import AIWorker, AIWorkerStatus
from app.repositories.base import AsyncRepository


class AIWorkerRepository(AsyncRepository[AIWorker]):
    def __init__(self) -> None:
        super().__init__(AIWorker)

    async def get_by_worker_name(self, session: AsyncSession, worker_name: str) -> AIWorker | None:
        return await self.get_by_field(session, "worker_name", worker_name)

    async def list(self, session: AsyncSession, *, page: int = 1, size: int = 20, status: AIWorkerStatus | None = None, order_by: str = "-last_heartbeat") -> tuple[list[AIWorker], int]:
        statement = select(AIWorker)
        count_statement = select(func.count()).select_from(AIWorker)
        if status is not None:
            statement = statement.where(AIWorker.status == status)
            count_statement = count_statement.where(AIWorker.status == status)

        sort_field_name = order_by[1:] if order_by.startswith(("-", "+")) else order_by
        if hasattr(AIWorker, sort_field_name):
            sort_field = getattr(AIWorker, sort_field_name)
            statement = statement.order_by(sort_field.desc() if order_by.startswith("-") else sort_field.asc())

        statement = statement.offset((page - 1) * size).limit(size)
        items = (await session.execute(statement)).scalars().all()
        total = int((await session.execute(count_statement)).scalar_one())
        return items, total

    async def count_by_status(self, session: AsyncSession, status: AIWorkerStatus) -> int:
        statement = select(func.count()).select_from(AIWorker).where(AIWorker.status == status)
        return int((await session.execute(statement)).scalar_one())

    async def sweep_expired(self, session: AsyncSession, timeout_seconds: int) -> list[AIWorker]:
        threshold = datetime.now(timezone.utc) - timedelta(seconds=timeout_seconds)
        statement = select(AIWorker).where(AIWorker.last_heartbeat.is_not(None)).where(AIWorker.last_heartbeat < threshold).where(AIWorker.status != AIWorkerStatus.OFFLINE)
        expired_workers = (await session.execute(statement)).scalars().all()
        for worker in expired_workers:
            worker.status = AIWorkerStatus.OFFLINE
        if expired_workers:
            await session.flush()
        return expired_workers
