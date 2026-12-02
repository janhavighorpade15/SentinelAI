from __future__ import annotations

import asyncio
import contextlib

from app.logging.logger import get_logger
from app.workers.manager import WorkerManager

logger = get_logger("workers.supervisor")


class WorkerSupervisor:
    def __init__(self, manager: WorkerManager, check_interval_seconds: int = 5) -> None:
        self.manager = manager
        self.check_interval_seconds = check_interval_seconds
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        await self.manager.start_all()
        self._task = asyncio.create_task(self._watch_loop(), name="worker-supervisor")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        await self.manager.stop_all()

    async def _watch_loop(self) -> None:
        while True:
            await self.manager.ensure_running()
            await asyncio.sleep(self.check_interval_seconds)
