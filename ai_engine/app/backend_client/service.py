from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from typing import Any

from app.backend_client.client import BackendClient
from app.backend_client.queues import DeadLetterQueue, OfflineQueue, PendingItem, RetryQueue, TransmissionMetrics
from app.backend_client.serializer import EventSerializer
from app.config.settings import Settings
from app.logging.logger import get_logger
from app.rules.models import RuleEvent

logger = get_logger("backend.service")


class BackendCommunicationService:
    def __init__(
        self,
        settings: Settings,
        backend_client: BackendClient | None = None,
        serializer: EventSerializer | None = None,
    ) -> None:
        self.settings = settings
        self.backend_client = backend_client or BackendClient(settings=settings)
        self.serializer = serializer or EventSerializer()

        self.pending_queue: asyncio.Queue[PendingItem] = asyncio.Queue(maxsize=max(1, settings.backend_queue_size))
        self.retry_queue = RetryQueue()
        self.offline_queue = OfflineQueue()
        self.dead_letter_queue = DeadLetterQueue()
        self.metrics = TransmissionMetrics()

        self._worker_task: asyncio.Task[None] | None = None
        self._retry_task: asyncio.Task[None] | None = None
        self._heartbeat_task: asyncio.Task[None] | None = None
        self._running = False
        self._heartbeat_provider: Callable[[], dict[str, Any]] | None = None

    async def start(self, heartbeat_provider: Callable[[], dict[str, Any]] | None = None) -> None:
        if self._running:
            return
        self._running = True
        self._heartbeat_provider = heartbeat_provider
        self._worker_task = asyncio.create_task(self._worker_loop(), name="backend-comm-worker")
        self._retry_task = asyncio.create_task(self._retry_loop(), name="backend-comm-retry")
        if heartbeat_provider is not None:
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(), name="backend-heartbeat")

    async def stop(self) -> None:
        self._running = False
        for task in (self._worker_task, self._retry_task, self._heartbeat_task):
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
        await self.backend_client.close()

    def enqueue_events(self, events: list[RuleEvent]) -> None:
        for event in events:
            payload = self.serializer.to_backend_event(event)
            item = PendingItem(event_payload=payload)
            self._enqueue_item(item)

    async def send_snapshot_metadata(self, payload: dict[str, Any]) -> bool:
        return await self.backend_client.post_snapshots(payload)

    async def send_video_clip_metadata(self, payload: dict[str, Any]) -> bool:
        return await self.backend_client.post_videos(payload)

    async def publish_stream_frame(self, camera_code: str, payload: dict[str, Any]) -> bool:
        return await self.backend_client.post_stream_frame(camera_code, payload)

    def metrics_snapshot(self) -> dict[str, int | float | bool]:
        self.metrics.pending_queue_size = self.pending_queue.qsize() + self.retry_queue.size() + self.offline_queue.size()
        return {
            "pending_queue_size": self.metrics.pending_queue_size,
            "events_sent": self.metrics.events_sent,
            "events_failed": self.metrics.events_failed,
            "retry_count": self.metrics.retry_count,
            "backend_status": "online" if self.metrics.backend_online else "offline",
        }

    def _enqueue_item(self, item: PendingItem, *, allow_offline_queue: bool = True) -> None:
        if allow_offline_queue and not self.metrics.backend_online:
            self.offline_queue.enqueue(item)
            return

        try:
            self.pending_queue.put_nowait(item)
        except asyncio.QueueFull:
            self.offline_queue.enqueue(item)
            logger.warning("backend_pending_queue_full", extra={"size": self.pending_queue.qsize()})

    async def _worker_loop(self) -> None:
        while self._running:
            item = await self.pending_queue.get()
            await self._dispatch_item(item)
            self.pending_queue.task_done()

    async def _dispatch_item(self, item: PendingItem) -> None:
        ok = await self.backend_client.post_events(item.event_payload)
        if ok:
            if not self.metrics.backend_online:
                logger.info("backend_online")
            self.metrics.backend_online = True
            self.metrics.events_sent += 1
            logger.info("event_sent", extra={"event_id": item.event_payload.get("event_id")})
            return

        if self.metrics.backend_online:
            logger.warning("backend_offline")
        self.metrics.backend_online = False

        if item.attempt < max(0, self.settings.max_retries):
            item.attempt += 1
            delay = max(0.01, self.settings.retry_delay) * (2 ** (item.attempt - 1))
            self.retry_queue.schedule(item, delay_seconds=delay)
            self.metrics.retry_count += 1
            logger.warning(
                "retry_scheduled",
                extra={"event_id": item.event_payload.get("event_id"), "attempt": item.attempt, "delay_seconds": delay},
            )
            return

        self.dead_letter_queue.add(item)
        self.metrics.events_failed += 1
        logger.error("event_failed", extra={"event_id": item.event_payload.get("event_id")})

    async def _retry_loop(self) -> None:
        while self._running:
            if not self.metrics.backend_online:
                health = await self.backend_client.get_backend_health()
                if health.get("status") not in {"unavailable", "error"}:
                    self.metrics.backend_online = True
                    logger.info("backend_online")
                    for item in self.offline_queue.pop_all():
                        self._enqueue_item(item)

            ready = self.retry_queue.pop_ready()
            for item in ready:
                self._enqueue_item(item, allow_offline_queue=False)

            await asyncio.sleep(0.05)

    async def _heartbeat_loop(self) -> None:
        interval = max(1, int(self.settings.heartbeat_interval_seconds))
        while self._running:
            await asyncio.sleep(interval)
            if self._heartbeat_provider is None:
                continue
            payload = self._heartbeat_provider()
            ok = await self.backend_client.post_heartbeat(payload)
            if ok:
                logger.info("heartbeat_sent")
            else:
                logger.warning("heartbeat_failed")
