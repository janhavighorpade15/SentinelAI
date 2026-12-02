from __future__ import annotations

import asyncio
import contextlib
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from time import perf_counter
from typing import Any

from app.backend_client.service import BackendCommunicationService
from app.config.settings import Settings
from app.evidence.cleanup import EvidenceCleanupService
from app.evidence.models import BufferedFrame, EvidenceOverlay, EvidenceRecord
from app.evidence.recorder import CircularFrameBuffer, VideoRecorder
from app.evidence.serializer import EvidenceSerializer
from app.evidence.snapshot import SnapshotManager
from app.evidence.storage import EvidenceStorage
from app.logging.logger import get_logger
from app.rules.models import RuleEvent

logger = get_logger("evidence.manager")


@dataclass(slots=True)
class _EvidenceTaskItem:
    event: RuleEvent
    frame: Any


@dataclass(slots=True)
class EvidenceMetrics:
    saved_count: int = 0
    failed_count: int = 0
    average_save_latency_ms: float = 0.0
    save_latencies_ms: deque[float] = field(default_factory=lambda: deque(maxlen=300))


class EvidenceManager:
    def __init__(self, settings: Settings, backend_service: BackendCommunicationService) -> None:
        self.settings = settings
        self.backend_service = backend_service

        self.storage = EvidenceStorage(Path(settings.evidence_storage_path))
        self.snapshot_manager = SnapshotManager(settings.snapshot_quality)
        self.video_recorder = VideoRecorder(display_fps=settings.display_fps)
        self.cleanup_service = EvidenceCleanupService(settings.evidence_retention_days)
        self.serializer = EvidenceSerializer(self.storage)

        max_buffer_seconds = max(1, int(settings.video_duration_seconds))
        max_frames = max(1, int(max_buffer_seconds * max(1, int(settings.display_fps))))
        self.buffers_by_camera: dict[str, CircularFrameBuffer] = {}
        self.max_frames = max_frames

        self._event_queue: asyncio.Queue[_EvidenceTaskItem] = asyncio.Queue(maxsize=2000)
        self._worker_task: asyncio.Task[None] | None = None
        self._cleanup_task: asyncio.Task[None] | None = None
        self._running = False
        self._overlay_by_camera: dict[str, EvidenceOverlay] = {}
        self.metrics = EvidenceMetrics()
        self._video_write_attempts = 2
        self._snapshot_write_attempts = 2

    async def start(self) -> None:
        if self._running or not self.settings.enable_event_evidence:
            return
        self.storage.ensure_directories()
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop(), name="evidence-worker")
        self._cleanup_task = asyncio.create_task(self._cleanup_loop(), name="evidence-cleanup")

    async def stop(self) -> None:
        self._running = False
        for task in (self._worker_task, self._cleanup_task):
            if task is None:
                continue
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._worker_task = None
        self._cleanup_task = None

    def ingest_frame(self, camera_id: str, frame: Any, timestamp: datetime | None = None) -> None:
        if not self.settings.enable_event_evidence:
            return
        ts = timestamp or datetime.now(UTC)
        buffer = self.buffers_by_camera.setdefault(camera_id, CircularFrameBuffer(max_frames=self.max_frames))
        buffered = BufferedFrame(camera_id=camera_id, timestamp=ts, frame=frame.copy() if hasattr(frame, "copy") else frame)
        buffer.append(buffered)

    def enqueue_events(self, events: list[RuleEvent], frame: Any) -> None:
        if not self.settings.enable_event_evidence:
            return
        for event in events:
            item = _EvidenceTaskItem(event=event, frame=frame.copy() if hasattr(frame, "copy") else frame)
            try:
                self._event_queue.put_nowait(item)
            except asyncio.QueueFull:
                logger.warning("evidence_queue_full", extra={"camera_id": event.camera_id})

    def get_overlay(self, camera_id: str) -> tuple[str, str] | None:
        item = self._overlay_by_camera.get(camera_id)
        if item is None:
            return None
        if datetime.now(UTC) >= item.expires_at:
            self._overlay_by_camera.pop(camera_id, None)
            return None
        return item.message, item.event_id

    def memory_impact_mb(self) -> float:
        total = 0
        for frame_buffer in self.buffers_by_camera.values():
            total += frame_buffer.memory_bytes()
        return round(total / (1024 * 1024), 2)

    def average_save_latency_ms(self) -> float:
        return self.metrics.average_save_latency_ms

    async def _worker_loop(self) -> None:
        while self._running:
            item = await self._event_queue.get()
            started = perf_counter()
            try:
                await self._process_event(item)
            except Exception as exc:  # noqa: BLE001
                self.metrics.failed_count += 1
                logger.error("recording_failure", extra={"camera_id": item.event.camera_id, "error": str(exc)})
            finally:
                elapsed_ms = (perf_counter() - started) * 1000.0
                self.metrics.save_latencies_ms.append(elapsed_ms)
                self.metrics.average_save_latency_ms = round(
                    sum(self.metrics.save_latencies_ms) / len(self.metrics.save_latencies_ms),
                    2,
                )
                self._event_queue.task_done()

    async def _process_event(self, item: _EvidenceTaskItem) -> None:
        event = item.event
        camera_id = event.camera_id

        snapshot_path: Path | None = None
        video_path: Path | None = None

        if self.settings.enable_snapshot_capture:
            for attempt in range(1, self._snapshot_write_attempts + 1):
                self.storage.ensure_directories()
                candidate_snapshot = self.storage.snapshot_path_for(camera_id, event.timestamp)
                ok = await asyncio.to_thread(self.snapshot_manager.save, item.frame, candidate_snapshot)
                if ok:
                    snapshot_path = candidate_snapshot
                    logger.info("snapshot_saved", extra={"camera_id": camera_id, "path": str(snapshot_path), "attempt": attempt})
                    break
                logger.warning("snapshot_save_failed", extra={"camera_id": camera_id, "attempt": attempt, "path": str(candidate_snapshot)})

        if self.settings.enable_video_recording:
            logger.info("video_recording_started", extra={"camera_id": camera_id, "event_id": str(event.event_id)})
            video_path = await self._record_video_clip(event)
            if video_path is not None:
                logger.info("video_recording_finished", extra={"camera_id": camera_id, "path": str(video_path)})

        record = EvidenceRecord(
            event_id=str(event.event_id),
            camera_id=event.camera_id,
            track_id=event.track_id,
            rule_name=event.event_type,
            zone_name=event.zone_id,
            timestamp=event.timestamp,
            snapshot_path=snapshot_path,
            video_path=video_path,
            confidence=event.confidence,
            event_type=event.event_type,
            severity=event.severity,
            processing_time_ms=self.metrics.average_save_latency_ms,
            metadata=dict(event.metadata),
        )

        payload = self.serializer.to_backend_payload(record)
        await self._send_metadata(payload)

        status_parts: list[str] = []
        if snapshot_path is not None:
            status_parts.append("SNAPSHOT SAVED")
        if video_path is not None:
            status_parts.append("VIDEO SAVED")
        if status_parts:
            self._overlay_by_camera[camera_id] = EvidenceOverlay(
                message=" | ".join(status_parts),
                event_id=str(event.event_id),
                expires_at=datetime.now(UTC) + timedelta(seconds=2),
            )

        self.metrics.saved_count += 1

    async def _record_video_clip(self, event: RuleEvent) -> Path | None:
        camera_id = event.camera_id
        frame_buffer = self.buffers_by_camera.get(camera_id)
        if frame_buffer is None:
            return None

        pre_seconds = max(0, int(self.settings.pre_event_buffer_seconds))
        post_seconds = max(0, int(self.settings.post_event_buffer_seconds))

        start_time = event.timestamp - timedelta(seconds=pre_seconds)
        if post_seconds > 0:
            await asyncio.sleep(post_seconds)
        end_time = event.timestamp + timedelta(seconds=post_seconds)

        frames = frame_buffer.frames_in_range(start_time, end_time)
        if not frames:
            latest = frame_buffer.latest()
            if latest is not None:
                frames = [latest]
        if not frames:
            return None

        for attempt in range(1, self._video_write_attempts + 1):
            self.storage.ensure_directories()
            output_path = self.storage.video_path_for(camera_id, event.timestamp if attempt == 1 else datetime.now(UTC))
            ok = await asyncio.to_thread(self.video_recorder.write_clip, output_path, frames)
            if ok:
                return output_path
            logger.warning("recording_failure", extra={"camera_id": camera_id, "reason": "video_write_failed", "attempt": attempt})
            if attempt < self._video_write_attempts:
                await asyncio.sleep(0.1)
        return None

    async def _send_metadata(self, payload: dict[str, object]) -> None:
        snapshot_ok = await self.backend_service.send_snapshot_metadata(payload)
        video_ok = await self.backend_service.send_video_clip_metadata(payload)
        if snapshot_ok or video_ok:
            logger.info("evidence_uploaded", extra={"event_id": payload.get("event_id")})

    async def _cleanup_loop(self) -> None:
        while self._running:
            await asyncio.to_thread(self.cleanup_service.run, [self.storage.snapshot_dir, self.storage.video_dir])
            await asyncio.sleep(3600)
