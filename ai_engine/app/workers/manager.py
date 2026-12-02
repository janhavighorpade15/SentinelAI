from __future__ import annotations

import asyncio
import contextlib
import base64
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import perf_counter
from typing import Any

import cv2
import psutil

from app.backend_client.service import BackendCommunicationService
from app.camera.manager import CameraManager
from app.camera.models import CameraWorkerState, ProcessedFramePacket
from app.config.settings import Settings
from app.detectors.base import DetectionCollection, DetectionResult
from app.detectors.engine import InferenceService
from app.detectors.loader import ModelLoader
from app.detectors.visualization import DetectionVisualizer
from app.detectors.yolo import YOLODetector
from app.evidence.manager import EvidenceManager
from app.logging.logger import get_logger
from app.rules.engine import RuleEngine
from app.rules.manager import RuleManager
from app.rules.models import RuleEvent
from app.tracking.manager import TrackingManager
from app.tracking.visualization import TrackingVisualizer
from app.workers.models import WorkerStatus
from app.zones.loader import ZoneLoader
from app.zones.manager import ZoneManager
from app.zones.models import Zone, ZoneType
from app.zones.visualization import ZoneVisualizer

logger = get_logger("workers.manager")


@dataclass(slots=True)
class _InferenceStageItem:
    packet: ProcessedFramePacket
    detection_collection: DetectionCollection


@dataclass(slots=True)
class _VisualizationStageItem:
    packet: ProcessedFramePacket
    detection_collection: DetectionCollection
    tracked: list[Any]
    events: list[RuleEvent]


@dataclass(slots=True)
class _CameraPipelineMetrics:
    capture_fps: float = 0.0
    inference_fps: float = 0.0
    tracking_fps: float = 0.0
    display_fps: float = 0.0
    avg_inference_time_ms: float = 0.0
    avg_capture_time_ms: float = 0.0
    dropped_frames: int = 0
    inference_dropped_frames: int = 0


@dataclass(slots=True)
class _CameraPipelineContext:
    camera_id: str
    frame_queue_size: int
    frame_queue: deque[ProcessedFramePacket] = field(default_factory=deque)
    inference_queue: deque[_InferenceStageItem] = field(default_factory=deque)
    visualization_queue: deque[_VisualizationStageItem] = field(default_factory=deque)
    backend_queue: deque[list[RuleEvent]] = field(default_factory=deque)
    last_capture_frame_id: int = 0
    capture_times_ms: deque[float] = field(default_factory=lambda: deque(maxlen=300))
    inference_times_ms: deque[float] = field(default_factory=lambda: deque(maxlen=300))
    capture_fps_window: deque[float] = field(default_factory=lambda: deque(maxlen=120))
    inference_fps_window: deque[float] = field(default_factory=lambda: deque(maxlen=120))
    tracking_fps_window: deque[float] = field(default_factory=lambda: deque(maxlen=120))
    display_fps_window: deque[float] = field(default_factory=lambda: deque(maxlen=120))
    last_detection_collection: DetectionCollection | None = None
    metrics: _CameraPipelineMetrics = field(default_factory=_CameraPipelineMetrics)
    last_metrics_log_ts: float = 0.0

    def queue_depth(self) -> int:
        return len(self.frame_queue)


@dataclass
class WorkerManager:
    settings: Settings
    backend_service: BackendCommunicationService = field(init=False)
    camera_manager: CameraManager = field(init=False)
    tracking_manager: TrackingManager = field(init=False)
    zone_manager: ZoneManager = field(init=False)
    rule_engine: RuleEngine = field(init=False)
    inference_service: InferenceService = field(init=False)
    detection_visualizer: DetectionVisualizer = field(init=False)
    tracking_visualizer: TrackingVisualizer = field(init=False)
    zone_visualizer: ZoneVisualizer = field(init=False)
    evidence_manager: EvidenceManager = field(init=False)
    statuses: dict[str, WorkerStatus] = field(default_factory=dict)
    pipeline_tasks: dict[str, asyncio.Task[None]] = field(default_factory=dict)
    last_frame_id_by_camera: dict[str, int] = field(default_factory=dict)
    latest_rendered_by_camera: dict[str, object] = field(default_factory=dict)
    recent_events_by_camera: dict[str, deque] = field(default_factory=dict)
    camera_display_names: dict[str, str] = field(default_factory=dict)
    inference_time_ms_by_camera: dict[str, deque] = field(default_factory=dict)
    pipeline_contexts: dict[str, _CameraPipelineContext] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.backend_service = BackendCommunicationService(settings=self.settings)
        self.camera_manager = CameraManager(settings=self.settings)
        detector = YOLODetector(
            model_loader=ModelLoader(self.settings.yolo_model_path, device=self.settings.yolo_device),
            device=self.settings.yolo_device,
            confidence_threshold=self.settings.yolo_confidence,
            iou_threshold=self.settings.yolo_iou,
            image_size=self.settings.yolo_image_size,
            supported_classes=tuple(self.settings.supported_classes_list or ["person"]),
        )
        self.inference_service = InferenceService(detector=detector)
        self.detection_visualizer = DetectionVisualizer()
        self.tracking_visualizer = TrackingVisualizer()
        self.zone_visualizer = ZoneVisualizer()
        self.tracking_manager = TrackingManager(settings=self.settings)
        zones = ZoneLoader().load(self.settings.zones_path)
        self.zone_manager = ZoneManager(zones=zones)
        self.rule_engine = RuleEngine(
            zone_manager=self.zone_manager,
            rule_manager=RuleManager(),
            event_sink=self._enqueue_backend_events,
        )
        self.evidence_manager = EvidenceManager(settings=self.settings, backend_service=self.backend_service)
        logger.info("yolo_loaded", extra={"model_path": self.settings.yolo_model_path, "device": self.settings.yolo_device})
        logger.info("tracking_started")
        logger.info("rule_engine_started")

    async def start_all(self) -> None:
        self.camera_manager.load_configured_cameras()
        for config in self.camera_manager.registry.cameras.values():
            self.camera_display_names[config.camera_id] = config.camera_name or config.camera_id
            self.pipeline_contexts[config.camera_id] = _CameraPipelineContext(
                camera_id=config.camera_id,
                frame_queue_size=max(1, int(self.settings.frame_queue_size)),
            )
        await self.camera_manager.start_all_workers()
        await self.backend_service.start(heartbeat_provider=self._heartbeat_payload)
        await self.evidence_manager.start()
        await self._ensure_pipeline_tasks()
        self._sync_statuses()

    async def stop_all(self) -> None:
        await self._stop_pipeline_tasks()
        await self.evidence_manager.stop()
        await self.camera_manager.stop_all_workers()
        await self.backend_service.stop()
        with contextlib.suppress(Exception):
            cv2.destroyAllWindows()
        self.statuses = {camera_id: WorkerStatus.STOPPED for camera_id in self.camera_manager.registry.list_ids()}
        logger.info("shutdown_complete")

    async def ensure_running(self) -> None:
        with contextlib.suppress(Exception):
            await self.camera_manager.restart_failed_workers()
        await self._ensure_pipeline_tasks()
        self._sync_statuses()

    def running_workers(self) -> int:
        return sum(1 for status in self.camera_manager.registry.statuses.values() if status == CameraWorkerState.RUNNING)

    def running_cameras(self) -> int:
        return self.camera_manager.camera_count()

    def tracking_metrics(self) -> dict[str, int | float]:
        return self.tracking_manager.metrics_snapshot()

    def zone_metrics(self) -> dict[str, int]:
        return self.zone_manager.metrics_snapshot()

    def rule_metrics(self) -> dict[str, int]:
        return self.rule_engine.metrics_snapshot()

    def backend_metrics(self) -> dict[str, int | float | bool]:
        return self.backend_service.metrics_snapshot()

    def performance_metrics(self, camera_id: str | None = None) -> dict[str, int | float]:
        selected: list[_CameraPipelineContext]
        if camera_id is not None and camera_id in self.pipeline_contexts:
            selected = [self.pipeline_contexts[camera_id]]
        else:
            selected = list(self.pipeline_contexts.values())

        capture_fps_values = [ctx.metrics.capture_fps for ctx in selected if ctx.metrics.capture_fps > 0]
        inference_fps_values = [ctx.metrics.inference_fps for ctx in selected if ctx.metrics.inference_fps > 0]
        display_fps_values = [ctx.metrics.display_fps for ctx in selected if ctx.metrics.display_fps > 0]
        queue_depth = sum(ctx.queue_depth() for ctx in selected)
        dropped_frames = sum(ctx.metrics.dropped_frames for ctx in selected)
        dropped_inference = sum(ctx.metrics.inference_dropped_frames for ctx in selected)

        cpu = psutil.cpu_percent(interval=0.0)
        ram = psutil.virtual_memory().percent

        gpu_usage = 0.0
        with contextlib.suppress(Exception):
            import torch

            if torch.cuda.is_available():
                total_mem = float(torch.cuda.get_device_properties(0).total_memory)
                used_mem = float(torch.cuda.memory_allocated(0))
                if total_mem > 0:
                    gpu_usage = round((used_mem / total_mem) * 100.0, 2)

        return {
            "capture_fps": round(sum(capture_fps_values) / len(capture_fps_values), 2) if capture_fps_values else 0.0,
            "inference_fps": round(sum(inference_fps_values) / len(inference_fps_values), 2) if inference_fps_values else 0.0,
            "display_fps": round(sum(display_fps_values) / len(display_fps_values), 2) if display_fps_values else 0.0,
            "queue_depth": queue_depth,
            "dropped_frames": dropped_frames,
            "dropped_inference_frames": dropped_inference,
            "avg_inference_time_ms": self.average_inference_time_ms(camera_id),
            "avg_capture_time_ms": round(
                sum(ctx.metrics.avg_capture_time_ms for ctx in selected) / len(selected),
                2,
            ) if selected else 0.0,
            "cpu_usage_percent": cpu,
            "memory_usage_percent": ram,
            "gpu_usage_percent": gpu_usage,
            "avg_evidence_save_latency_ms": self.evidence_manager.average_save_latency_ms(),
            "evidence_memory_impact_mb": self.evidence_manager.memory_impact_mb(),
        }

    def latest_annotated_frame(self, camera_id: str):
        return self.latest_rendered_by_camera.get(camera_id)

    def latest_events(self, camera_id: str, limit: int = 10):
        events = self.recent_events_by_camera.get(camera_id)
        if events is None:
            return []
        return list(events)[-max(1, limit):]

    def average_inference_time_ms(self, camera_id: str | None = None) -> float:
        if camera_id is not None:
            values = self.inference_time_ms_by_camera.get(camera_id, deque())
            return round(sum(values) / len(values), 2) if values else 0.0

        merged: list[float] = []
        for values in self.inference_time_ms_by_camera.values():
            merged.extend(values)
        return round(sum(merged) / len(merged), 2) if merged else 0.0

    def module_validation_snapshot(self) -> dict[str, bool]:
        backend = self.backend_metrics()
        health = self.camera_manager.aggregate_health()
        return {
            "camera": health.get("total_cameras", 0) > 0 and health.get("online_cameras", 0) >= 0,
            "yolo": self.average_inference_time_ms() > 0,
            "tracking": len(self.tracking_manager.trackers) > 0,
            "zones": self.zone_metrics().get("zones_loaded", 0) > 0,
            "rules": self.rule_metrics().get("rule_evaluations", 0) > 0,
            "backend": backend.get("backend_status") in {"online", "offline"},
            "heartbeat": self.backend_service._heartbeat_task is not None and not self.backend_service._heartbeat_task.done(),
            "retry_queue": self.backend_service.retry_queue.size() >= 0 and self.backend_service.offline_queue.size() >= 0,
            "health_metrics": health.get("total_cameras", 0) > 0,
            "visualization": bool(self.latest_rendered_by_camera),
        }

    def _heartbeat_payload(self) -> dict[str, object]:
        performance = self.performance_metrics()
        any_running = any(status == WorkerStatus.RUNNING for status in self.statuses.values())
        worker_status = "online" if any_running else "degraded"

        return {
            "worker_name": self.settings.ai_engine_name,
            "worker_type": "vision",
            "version": "1.0.0",
            "host": f"{self.settings.health_api_host}:{self.settings.health_api_port}",
            "status": worker_status,
            "last_heartbeat": datetime.now(UTC).isoformat(),
            "gpu_name": "disabled" if not self.settings.gpu_enabled else "enabled",
            "gpu_memory": None,
            "fps": float(performance.get("display_fps", 0.0)),
            "metadata": {
                "worker_status": {key: value.value for key, value in self.statuses.items()},
                "camera_status": {key: value.value for key, value in self.camera_manager.registry.statuses.items()},
                "camera_metrics": self.camera_manager.aggregate_health(),
                "tracking_metrics": self.tracking_metrics(),
                "zone_metrics": self.zone_metrics(),
                "rule_metrics": self.rule_metrics(),
                "backend_connectivity": self.backend_service.metrics.backend_online,
                "performance_metrics": performance,
            },
        }

    async def _ensure_pipeline_tasks(self) -> None:
        for config in self.camera_manager.registry.enabled_configs():
            task = self.pipeline_tasks.get(config.camera_id)
            if task is not None and not task.done():
                continue
            self.recent_events_by_camera.setdefault(config.camera_id, deque(maxlen=50))
            context = self.pipeline_contexts.setdefault(
                config.camera_id,
                _CameraPipelineContext(camera_id=config.camera_id, frame_queue_size=max(1, int(self.settings.frame_queue_size))),
            )
            context.frame_queue = deque(maxlen=context.frame_queue_size)
            context.inference_queue = deque(maxlen=context.frame_queue_size)
            context.visualization_queue = deque(maxlen=context.frame_queue_size)
            context.backend_queue = deque(maxlen=max(1, min(200, int(self.settings.frame_queue_size * 4))))
            self.pipeline_tasks[config.camera_id] = asyncio.create_task(
                self._camera_runtime_loop(config.camera_id),
                name=f"pipeline-{config.camera_id}",
            )

    async def _stop_pipeline_tasks(self) -> None:
        tasks = list(self.pipeline_tasks.values())
        for task in tasks:
            task.cancel()
        for task in tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self.pipeline_tasks.clear()

    async def _camera_runtime_loop(self, camera_id: str) -> None:
        context = self.pipeline_contexts[camera_id]

        while True:
            pending: set[asyncio.Task[Any]] = set()
            stage_tasks = [
                asyncio.create_task(self._capture_stage(camera_id, context), name=f"capture-{camera_id}"),
                asyncio.create_task(self._inference_stage(camera_id, context), name=f"infer-{camera_id}"),
                asyncio.create_task(self._tracking_stage(camera_id, context), name=f"track-{camera_id}"),
                asyncio.create_task(self._backend_stage(camera_id, context), name=f"backend-{camera_id}"),
                asyncio.create_task(self._visualization_stage(camera_id, context), name=f"viz-{camera_id}"),
            ]

            try:
                done, pending = await asyncio.wait(stage_tasks, return_when=asyncio.FIRST_EXCEPTION)
                for item in done:
                    exc = item.exception()
                    if exc is not None:
                        raise exc
            except asyncio.CancelledError:
                for task in stage_tasks:
                    task.cancel()
                for task in stage_tasks:
                    with contextlib.suppress(asyncio.CancelledError):
                        await task
                raise
            except Exception as exc:  # noqa: BLE001
                logger.exception("camera_pipeline_stage_failed", extra={"camera_id": camera_id, "error": str(exc)})
                for task in stage_tasks:
                    task.cancel()
                for task in stage_tasks:
                    with contextlib.suppress(asyncio.CancelledError):
                        await task
                await asyncio.sleep(0.05)
            finally:
                for task in pending:
                    task.cancel()

    async def _capture_stage(self, camera_id: str, context: _CameraPipelineContext) -> None:
        min_interval = 1.0 / max(1.0, float(self.settings.max_capture_fps))
        last_poll = perf_counter()

        while True:
            started = perf_counter()
            packet = self.camera_manager.latest_frame(camera_id)
            if packet is not None and packet.frame_id > context.last_capture_frame_id:
                context.last_capture_frame_id = packet.frame_id
                self._append_with_drop(
                    context.frame_queue,
                    packet,
                    camera_id=camera_id,
                    queue_name="frame_queue",
                    on_drop=lambda n: self._record_frame_drop(camera_id, context, n),
                )

                elapsed_ms = max(0.0, (perf_counter() - started) * 1000.0)
                context.capture_times_ms.append(elapsed_ms)
                context.metrics.avg_capture_time_ms = round(sum(context.capture_times_ms) / len(context.capture_times_ms), 2)
                self._update_rate_window(context.capture_fps_window)
                context.metrics.capture_fps = self._window_rate(context.capture_fps_window)

            remaining = max(0.0, min_interval - (perf_counter() - last_poll))
            last_poll = perf_counter()
            await asyncio.sleep(min(0.01, remaining) if remaining > 0 else 0.001)

    async def _inference_stage(self, camera_id: str, context: _CameraPipelineContext) -> None:
        process_every_n = max(1, int(self.settings.process_every_n_frame))

        while True:
            packet = self._pop_latest(context.frame_queue)
            if packet is None:
                await asyncio.sleep(0.002)
                continue

            should_skip = self.settings.enable_frame_skip and process_every_n > 1 and (packet.frame_id % process_every_n != 0)
            if should_skip:
                context.metrics.inference_dropped_frames += 1
                detection_collection = self._interpolated_collection(camera_id, packet, context.last_detection_collection)
            else:
                logger.info("inference_started", extra={"camera_id": camera_id, "frame_id": packet.frame_id})
                infer_start = perf_counter()
                detection_collection = await self.inference_service.run(
                    packet.frame,
                    camera_id=camera_id,
                    frame_number=packet.frame_id,
                )
                infer_elapsed_ms = max(0.0, (perf_counter() - infer_start) * 1000.0)
                measured = detection_collection.inference_time_ms or infer_elapsed_ms
                context.inference_times_ms.append(measured)
                context.metrics.avg_inference_time_ms = round(sum(context.inference_times_ms) / len(context.inference_times_ms), 2)
                context.last_detection_collection = detection_collection
                history = self.inference_time_ms_by_camera.setdefault(camera_id, deque(maxlen=300))
                history.append(measured)
                self._update_rate_window(context.inference_fps_window)
                context.metrics.inference_fps = self._window_rate(context.inference_fps_window)
                logger.info(
                    "inference_completed",
                    extra={"camera_id": camera_id, "frame_id": packet.frame_id, "inference_ms": round(measured, 2)},
                )

            item = _InferenceStageItem(packet=packet, detection_collection=detection_collection)
            self._append_with_drop(
                context.inference_queue,
                item,
                camera_id=camera_id,
                queue_name="inference_queue",
                on_drop=lambda n: self._record_frame_drop(camera_id, context, n),
            )

    async def _tracking_stage(self, camera_id: str, context: _CameraPipelineContext) -> None:
        while True:
            item = self._pop_latest(context.inference_queue)
            if item is None:
                await asyncio.sleep(0.002)
                continue

            self._ensure_demo_zone(camera_id, item.packet.frame)

            tracked = await self.tracking_manager.track(item.detection_collection)
            self._update_rate_window(context.tracking_fps_window)
            context.metrics.tracking_fps = self._window_rate(context.tracking_fps_window)

            events = self.rule_engine.process(camera_id, tracked, timestamp=item.packet.timestamp)
            queue = self.recent_events_by_camera.setdefault(camera_id, deque(maxlen=50))
            queue.extend(events)

            for event in events:
                if event.event_type == "person_enters_zone":
                    logger.info(
                        "restricted_zone_entered",
                        extra={"camera_id": camera_id, "track_id": event.track_id, "zone_id": event.zone_id},
                    )
                elif event.event_type == "person_exits_zone":
                    logger.info(
                        "restricted_zone_exited",
                        extra={"camera_id": camera_id, "track_id": event.track_id, "zone_id": event.zone_id},
                    )

            viz_item = _VisualizationStageItem(
                packet=item.packet,
                detection_collection=item.detection_collection,
                tracked=tracked,
                events=events,
            )
            self._append_with_drop(
                context.visualization_queue,
                viz_item,
                camera_id=camera_id,
                queue_name="visualization_queue",
                on_drop=lambda n: self._record_frame_drop(camera_id, context, n),
            )

    async def _backend_stage(self, camera_id: str, context: _CameraPipelineContext) -> None:
        while True:
            if not context.backend_queue:
                await asyncio.sleep(0.01)
                continue

            events = context.backend_queue.popleft()
            try:
                self.backend_service.enqueue_events(events)
            except Exception as exc:  # noqa: BLE001
                logger.error("backend_enqueue_failed", extra={"camera_id": camera_id, "error": str(exc)})

    async def _visualization_stage(self, camera_id: str, context: _CameraPipelineContext) -> None:
        min_display_interval = 1.0 / max(1.0, float(self.settings.display_fps))
        last_rendered_at = 0.0

        while True:
            item = self._pop_latest(context.visualization_queue)
            if item is None:
                await asyncio.sleep(0.002)
                continue

            now = perf_counter()
            if now - last_rendered_at < min_display_interval:
                await asyncio.sleep(max(0.0, min_display_interval - (now - last_rendered_at)))
            last_rendered_at = perf_counter()

            frame = item.packet.frame.copy() if hasattr(item.packet.frame, "copy") else item.packet.frame
            frame = self.detection_visualizer.draw(
                frame,
                item.detection_collection,
                fps=item.detection_collection.fps,
                camera_name=self.camera_display_names.get(camera_id, camera_id),
            )

            track_history = self.tracking_manager.history_by_camera.get(camera_id)
            frame = self.tracking_visualizer.draw(
                frame,
                item.tracked,
                fps=context.metrics.tracking_fps,
                draw_trajectory=True,
                history=track_history,
            )

            event_queue = self.recent_events_by_camera.setdefault(camera_id, deque(maxlen=50))
            state_by_track = self.rule_engine.track_state.get(camera_id, {})
            current_zone_by_track: dict[int, str] = {}
            zone_name_map = {zone.zone_id: zone.zone_name for zone in self.zone_manager.by_camera(camera_id)}
            for track_id, state in state_by_track.items():
                if state.current_zone_id:
                    current_zone_by_track[track_id] = zone_name_map.get(state.current_zone_id, state.current_zone_id)

            frame = self.zone_visualizer.draw(
                frame,
                self.zone_manager.by_camera(camera_id),
                item.tracked,
                current_zone_by_track,
                list(event_queue),
            )

            self.evidence_manager.ingest_frame(camera_id, frame, item.packet.timestamp)
            if item.events:
                self.evidence_manager.enqueue_events(item.events, frame)

            self._sync_statuses()
            camera_stats = self.camera_manager.get_stats(camera_id)
            worker_state = camera_stats.status.value if camera_stats is not None else "unknown"
            backend_status = self.backend_metrics().get("backend_status", "unknown")
            queue_depth = context.queue_depth()
            track_ids = [str(track.track_id) for track in item.tracked][:6]
            current_event = event_queue[-1].event_type if event_queue else "none"

            cv2.putText(frame, f"Capture FPS: {context.metrics.capture_fps:.2f}", (12, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Inference FPS: {context.metrics.inference_fps:.2f}", (12, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Tracking FPS: {context.metrics.tracking_fps:.2f}", (12, 84), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Display FPS: {context.metrics.display_fps:.2f}", (12, 104), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Queue Depth: {queue_depth}/{context.frame_queue_size}", (12, 124), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Backend: {backend_status}", (12, 144), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Camera: {worker_state}", (12, 164), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Track IDs: {', '.join(track_ids) if track_ids else 'none'}", (12, 184), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Current Event: {current_event}", (12, 204), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)

            overlay = self.evidence_manager.get_overlay(camera_id)
            if overlay is not None:
                message, event_id = overlay
                cv2.putText(frame, message, (12, 224), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2, cv2.LINE_AA)
                cv2.putText(frame, f"Evidence Event: {event_id}", (12, 244), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2, cv2.LINE_AA)

            self.latest_rendered_by_camera[camera_id] = frame
            publish_started = perf_counter()
            with contextlib.suppress(Exception):
                ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
                if ok:
                    payload = {
                        "frame_base64": base64.b64encode(encoded.tobytes()).decode("ascii"),
                        "timestamp": item.packet.timestamp.astimezone(UTC).isoformat(),
                        "fps": context.metrics.display_fps,
                        "capture_fps": context.metrics.capture_fps,
                        "inference_fps": context.metrics.inference_fps,
                        "tracking_fps": context.metrics.tracking_fps,
                        "display_fps": context.metrics.display_fps,
                        "avg_inference_time_ms": context.metrics.avg_inference_time_ms,
                        "avg_capture_time_ms": context.metrics.avg_capture_time_ms,
                        "health_status": worker_state,
                        "status": worker_state,
                        "resolution": f"{frame.shape[1]}x{frame.shape[0]}" if hasattr(frame, "shape") else None,
                        "backend_status": backend_status,
                        "metadata": {
                            "camera_id": camera_id,
                            "camera_name": self.camera_display_names.get(camera_id, camera_id),
                            "queue_depth": queue_depth,
                            "track_ids": track_ids,
                            "current_event": current_event,
                            "publish_ms": round((perf_counter() - publish_started) * 1000.0, 2),
                        },
                    }
                    await self.backend_service.publish_stream_frame(camera_id, payload)
            self._update_rate_window(context.display_fps_window)
            context.metrics.display_fps = self._window_rate(context.display_fps_window)

            if self.settings.enable_async_display:
                try:
                    cv2.imshow(f"SentinelAI - {camera_id}", frame)
                    cv2.waitKey(1)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("display_window_failed", extra={"camera_id": camera_id, "error": str(exc)})

            now_ts = perf_counter()
            if now_ts - context.last_metrics_log_ts >= 5.0:
                context.last_metrics_log_ts = now_ts
                logger.info(
                    "average_fps_latency",
                    extra={
                        "camera_id": camera_id,
                        "capture_fps": context.metrics.capture_fps,
                        "inference_fps": context.metrics.inference_fps,
                        "display_fps": context.metrics.display_fps,
                        "avg_inference_time_ms": context.metrics.avg_inference_time_ms,
                        "avg_capture_time_ms": context.metrics.avg_capture_time_ms,
                    },
                )

    def _append_with_drop(
        self,
        queue: deque,
        item: Any,
        *,
        camera_id: str,
        queue_name: str,
        on_drop: callable,
    ) -> None:
        if queue.maxlen is not None and len(queue) >= queue.maxlen:
            queue.popleft()
            on_drop(1)
            logger.warning("queue_full", extra={"camera_id": camera_id, "queue": queue_name, "size": len(queue)})
            logger.warning("frame_dropped", extra={"camera_id": camera_id, "queue": queue_name})
        queue.append(item)

    @staticmethod
    def _pop_latest(queue: deque[Any]) -> Any | None:
        if not queue:
            return None
        latest = queue.pop()
        queue.clear()
        return latest

    @staticmethod
    def _update_rate_window(window: deque[float]) -> None:
        window.append(perf_counter())

    @staticmethod
    def _window_rate(window: deque[float]) -> float:
        if len(window) <= 1:
            return 0.0
        duration = max(0.001, window[-1] - window[0])
        return round((len(window) - 1) / duration, 2)

    def _record_frame_drop(self, camera_id: str, context: _CameraPipelineContext, count: int) -> None:
        context.metrics.dropped_frames += max(0, count)
        self.camera_manager.health_monitor.record_drop(camera_id, count)

    def _enqueue_backend_events(self, events: list[RuleEvent]) -> None:
        if not events:
            return
        camera_id = events[0].camera_id
        context = self.pipeline_contexts.get(camera_id)
        if context is None:
            self.backend_service.enqueue_events(events)
            return
        self._append_with_drop(
            context.backend_queue,
            events,
            camera_id=camera_id,
            queue_name="backend_queue",
            on_drop=lambda n: self._record_frame_drop(camera_id, context, n),
        )

    def _interpolated_collection(
        self,
        camera_id: str,
        packet: ProcessedFramePacket,
        previous: DetectionCollection | None,
    ) -> DetectionCollection:
        if previous is None:
            return DetectionCollection(
                camera_id=camera_id,
                frame_number=packet.frame_id,
                timestamp=packet.timestamp,
                detections=[],
                inference_time_ms=0.0,
                fps=0.0,
            )

        detections: list[DetectionResult] = []
        for detection in previous.detections:
            copied = DetectionResult(
                class_name=detection.class_name,
                confidence=detection.confidence,
                bounding_box=detection.bounding_box,
                center_point=detection.center_point,
                timestamp=packet.timestamp,
                camera_id=camera_id,
                frame_number=packet.frame_id,
                metadata=dict(detection.metadata) | {"interpolated": True},
            )
            detections.append(copied)

        return DetectionCollection(
            camera_id=camera_id,
            frame_number=packet.frame_id,
            timestamp=packet.timestamp,
            detections=detections,
            inference_time_ms=0.0,
            fps=previous.fps,
        )

    async def _pipeline_loop(self, camera_id: str) -> None:
        # Backward-compatible single-loop path retained for tests that call _pipeline_loop directly.
        while True:
            try:
                packet = self.camera_manager.latest_frame(camera_id)
                if packet is None:
                    await asyncio.sleep(0.01)
                    continue

                last_frame_id = self.last_frame_id_by_camera.get(camera_id)
                if last_frame_id is not None and packet.frame_id <= last_frame_id:
                    await asyncio.sleep(0.005)
                    continue

                self.last_frame_id_by_camera[camera_id] = packet.frame_id
                self._ensure_demo_zone(camera_id, packet.frame)

                infer_start = perf_counter()
                detection_collection = await self.inference_service.run(
                    packet.frame,
                    camera_id=camera_id,
                    frame_number=packet.frame_id,
                )
                infer_elapsed_ms = max(0.0, (perf_counter() - infer_start) * 1000.0)
                history = self.inference_time_ms_by_camera.setdefault(camera_id, deque(maxlen=300))
                history.append(detection_collection.inference_time_ms or infer_elapsed_ms)

                tracked = await self.tracking_manager.track(detection_collection)
                events = self.rule_engine.process(camera_id, tracked, timestamp=packet.timestamp)

                queue = self.recent_events_by_camera.setdefault(camera_id, deque(maxlen=50))
                queue.extend(events)

                frame = packet.frame.copy() if hasattr(packet.frame, "copy") else packet.frame
                frame = self.detection_visualizer.draw(
                    frame,
                    detection_collection,
                    fps=detection_collection.fps,
                    camera_name=self.camera_display_names.get(camera_id, camera_id),
                )
                track_history = self.tracking_manager.history_by_camera.get(camera_id)
                frame = self.tracking_visualizer.draw(
                    frame,
                    tracked,
                    fps=self.tracking_metrics().get("tracking_fps", 0.0),
                    draw_trajectory=True,
                    history=track_history,
                )

                state_by_track = self.rule_engine.track_state.get(camera_id, {})
                current_zone_by_track: dict[int, str] = {}
                zone_name_map = {zone.zone_id: zone.zone_name for zone in self.zone_manager.by_camera(camera_id)}
                for track_id, state in state_by_track.items():
                    if state.current_zone_id:
                        current_zone_by_track[track_id] = zone_name_map.get(state.current_zone_id, state.current_zone_id)

                frame = self.zone_visualizer.draw(
                    frame,
                    self.zone_manager.by_camera(camera_id),
                    tracked,
                    current_zone_by_track,
                    list(queue),
                )

                self.latest_rendered_by_camera[camera_id] = frame
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                logger.exception("pipeline_loop_failed", extra={"camera_id": camera_id, "error": str(exc)})
                await asyncio.sleep(0.05)

    def _ensure_demo_zone(self, camera_id: str, frame: object) -> None:
        if self.zone_manager.by_camera(camera_id):
            return
        if not hasattr(frame, "shape"):
            return
        shape = getattr(frame, "shape")
        if not isinstance(shape, tuple) or len(shape) < 2:
            return

        height = int(shape[0])
        width = int(shape[1])
        if height <= 0 or width <= 0:
            return

        zone_width = int(width * 0.632)
        zone_height = int(height * 0.632)
        x0 = max(0, (width - zone_width) // 2)
        y0 = max(0, (height - zone_height) // 2)
        x1 = min(width - 1, x0 + zone_width)
        y1 = min(height - 1, y0 + zone_height)

        zone = Zone(
            zone_id=f"demo-zone-{camera_id}",
            zone_name="Demo Restricted Zone",
            camera_id=camera_id,
            polygon_points=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
            zone_type=ZoneType.RESTRICTED_AREA,
            enabled=True,
            priority=100,
            metadata={"auto_generated": True, "coverage_ratio": 0.4},
        )
        self.zone_manager.zones.append(zone)
        logger.info("demo_zone_created", extra={"camera_id": camera_id, "zone_id": zone.zone_id})

    def _sync_statuses(self) -> None:
        for camera_id, state in self.camera_manager.registry.statuses.items():
            self.statuses[camera_id] = self._to_worker_status(state)

    @staticmethod
    def _to_worker_status(state: CameraWorkerState) -> WorkerStatus:
        if state == CameraWorkerState.RUNNING:
            return WorkerStatus.RUNNING
        if state == CameraWorkerState.STARTING:
            return WorkerStatus.STARTING
        if state == CameraWorkerState.STOPPED:
            return WorkerStatus.STOPPED
        return WorkerStatus.FAILED
