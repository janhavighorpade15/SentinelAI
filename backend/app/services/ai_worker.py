"""AI worker lifecycle service."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import Settings
from app.core.exceptions import NotFoundError
from app.models.ai_worker import AIWorker, AIWorkerStatus
from app.repositories.ai_worker import AIWorkerRepository
from app.schemas.ai import AIServiceStatusResponse
from app.schemas.ai_worker import AIWorkerHeartbeatRequest, AIWorkerResponse
from app.schemas.common import PaginationMeta
from app.websocket.manager import WebSocketManager


class AIWorkerService:
    def __init__(self, repository: AIWorkerRepository | None = None, settings: Settings | None = None, websocket_manager: WebSocketManager | None = None) -> None:
        self.repository = repository or AIWorkerRepository()
        self.settings = settings
        self.websocket_manager = websocket_manager

    async def heartbeat(self, session: AsyncSession, payload: AIWorkerHeartbeatRequest) -> AIWorkerResponse:
        now = payload.last_heartbeat or datetime.now(timezone.utc)
        worker = await self.repository.get_by_worker_name(session, payload.worker_name)
        previous_status = worker.status if worker is not None else AIWorkerStatus.UNKNOWN

        if worker is None:
            worker = await self.repository.create(
                session,
                {
                    "worker_name": payload.worker_name,
                    "worker_type": payload.worker_type,
                    "version": payload.version,
                    "host": payload.host,
                    "status": AIWorkerStatus.ONLINE,
                    "last_heartbeat": now,
                    "gpu_name": payload.gpu_name,
                    "gpu_memory": payload.gpu_memory,
                    "fps": payload.fps,
                },
            )
        else:
            worker.worker_type = payload.worker_type
            worker.version = payload.version
            worker.host = payload.host
            worker.status = AIWorkerStatus.ONLINE
            worker.last_heartbeat = now
            worker.gpu_name = payload.gpu_name
            worker.gpu_memory = payload.gpu_memory
            worker.fps = payload.fps
            await session.flush()
            await session.refresh(worker)

        await session.commit()
        await self._broadcast_worker_status_change(worker, previous_status)
        return AIWorkerResponse.model_validate(worker, from_attributes=True)

    async def list_workers(self, session: AsyncSession, *, page: int = 1, size: int = 20, status: AIWorkerStatus | None = None) -> tuple[list[AIWorker], PaginationMeta]:
        items, total = await self.repository.list(session, page=page, size=size, status=status)
        total_pages = max((total + size - 1) // size, 1) if total else 1
        return items, PaginationMeta(page=page, size=size, total=total, total_pages=total_pages)

    async def sweep_expired_workers(self, session: AsyncSession) -> list[AIWorker]:
        timeout_seconds = self.settings.ai_worker_timeout_seconds if self.settings is not None else 90
        expired_workers = await self.repository.sweep_expired(session, timeout_seconds)
        if expired_workers:
            await session.commit()
            for worker in expired_workers:
                await self._broadcast_worker_event("worker_offline", worker)
        return expired_workers

    async def get_status_summary(self, session: AsyncSession) -> AIServiceStatusResponse:
        await self.sweep_expired_workers(session)
        online_workers = await self.repository.count_by_status(session, AIWorkerStatus.ONLINE)
        offline_workers = await self.repository.count_by_status(session, AIWorkerStatus.OFFLINE)
        latest_heartbeat = await self._latest_heartbeat(session)
        return AIServiceStatusResponse(
            status="ok",
            online_workers=online_workers,
            offline_workers=offline_workers,
            active_cameras=0,
            last_heartbeat=latest_heartbeat,
        )

    async def get_worker(self, session: AsyncSession, worker_id: UUID) -> AIWorker:
        worker = await self.repository.get(session, worker_id)
        if worker is None:
            raise NotFoundError("AI worker not found")
        return worker

    async def _latest_heartbeat(self, session: AsyncSession) -> datetime | None:
        workers, _ = await self.repository.list(session, page=1, size=1, order_by="-last_heartbeat")
        return workers[0].last_heartbeat if workers else None

    async def _broadcast_worker_status_change(self, worker: AIWorker, previous_status: AIWorkerStatus) -> None:
        if self.websocket_manager is None:
            return
        if previous_status != AIWorkerStatus.ONLINE:
            await self._broadcast_worker_event("worker_online", worker)

    async def _broadcast_worker_event(self, channel: str, worker: AIWorker) -> None:
        if self.websocket_manager is None:
            return
        await self.websocket_manager.broadcast(channel, AIWorkerResponse.model_validate(worker, from_attributes=True).model_dump(mode="json"))