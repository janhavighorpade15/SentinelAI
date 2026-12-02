from __future__ import annotations

import asyncio
from collections import deque
from datetime import UTC, datetime

import numpy as np
import pytest

from app.camera.models import CameraWorkerState
from app.camera.models import ProcessedFramePacket
from app.config.settings import Settings
from app.detectors.base import DetectionCollection
from app.detectors.base import DetectionResult
from app.rules.models import RuleEvent
from app.workers.manager import _CameraPipelineContext
from app.workers.manager import _VisualizationStageItem
from app.workers.manager import WorkerManager


def _packet(camera_id: str, frame_id: int) -> ProcessedFramePacket:
    return ProcessedFramePacket(
        camera_id=camera_id,
        frame_id=frame_id,
        frame=np.zeros((120, 160, 3), dtype=np.uint8),
        timestamp=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_frame_queue_drops_oldest_when_full() -> None:
    manager = WorkerManager(settings=Settings(frame_queue_size=2))
    dropped = {"count": 0}
    q: deque[ProcessedFramePacket] = deque(maxlen=2)

    manager._append_with_drop(
        q,
        _packet("cam-1", 1),
        camera_id="cam-1",
        queue_name="frame_queue",
        on_drop=lambda n: dropped.__setitem__("count", dropped["count"] + n),
    )
    manager._append_with_drop(
        q,
        _packet("cam-1", 2),
        camera_id="cam-1",
        queue_name="frame_queue",
        on_drop=lambda n: dropped.__setitem__("count", dropped["count"] + n),
    )
    manager._append_with_drop(
        q,
        _packet("cam-1", 3),
        camera_id="cam-1",
        queue_name="frame_queue",
        on_drop=lambda n: dropped.__setitem__("count", dropped["count"] + n),
    )

    assert [item.frame_id for item in q] == [2, 3]
    assert dropped["count"] == 1


@pytest.mark.asyncio
async def test_async_inference_consumes_latest_frame(monkeypatch) -> None:
    manager = WorkerManager(settings=Settings(frame_queue_size=5, process_every_n_frame=1, enable_frame_skip=False))
    context = _CameraPipelineContext(camera_id="cam-1", frame_queue_size=5)
    context.frame_queue = deque(maxlen=5)
    context.inference_queue = deque(maxlen=5)
    manager.pipeline_contexts["cam-1"] = context

    async def fake_infer(frame, camera_id: str, frame_number: int):
        await asyncio.sleep(0.01)
        return DetectionCollection(camera_id=camera_id, frame_number=frame_number, detections=[])

    monkeypatch.setattr(manager.inference_service, "run", fake_infer)

    for idx in range(1, 8):
        manager._append_with_drop(
            context.frame_queue,
            _packet("cam-1", idx),
            camera_id="cam-1",
            queue_name="frame_queue",
            on_drop=lambda _n: None,
        )

    task = asyncio.create_task(manager._inference_stage("cam-1", context))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert context.inference_queue
    latest = context.inference_queue[-1]
    assert latest.packet.frame_id == 7


@pytest.mark.asyncio
async def test_async_visualization_updates_latest_frame() -> None:
    manager = WorkerManager(settings=Settings(frame_queue_size=3, display_fps=120))
    manager.camera_display_names["cam-1"] = "cam-1"
    context = _CameraPipelineContext(camera_id="cam-1", frame_queue_size=3)
    context.visualization_queue = deque(maxlen=3)
    manager.pipeline_contexts["cam-1"] = context

    detection1 = DetectionCollection(
        camera_id="cam-1",
        frame_number=1,
        detections=[
            DetectionResult(
                class_name="person",
                confidence=0.9,
                bounding_box=(10.0, 10.0, 40.0, 60.0),
                center_point=(25.0, 35.0),
                timestamp=datetime.now(UTC),
                camera_id="cam-1",
                frame_number=1,
            )
        ],
    )
    detection2 = DetectionCollection(camera_id="cam-1", frame_number=2, detections=[])
    item1 = _VisualizationStageItem(packet=_packet("cam-1", 1), detection_collection=detection1, tracked=[], events=[])
    item2 = _VisualizationStageItem(packet=_packet("cam-1", 2), detection_collection=detection2, tracked=[], events=[])

    manager._append_with_drop(context.visualization_queue, item1, camera_id="cam-1", queue_name="viz", on_drop=lambda _n: None)
    manager._append_with_drop(context.visualization_queue, item2, camera_id="cam-1", queue_name="viz", on_drop=lambda _n: None)

    task = asyncio.create_task(manager._visualization_stage("cam-1", context))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    rendered = manager.latest_annotated_frame("cam-1")
    assert rendered is not None


def test_multi_camera_isolation_backend_queue() -> None:
    manager = WorkerManager(settings=Settings(frame_queue_size=3))
    manager.pipeline_contexts["cam-a"] = _CameraPipelineContext(camera_id="cam-a", frame_queue_size=3)
    manager.pipeline_contexts["cam-b"] = _CameraPipelineContext(camera_id="cam-b", frame_queue_size=3)
    manager.pipeline_contexts["cam-a"].backend_queue = deque(maxlen=4)
    manager.pipeline_contexts["cam-b"].backend_queue = deque(maxlen=4)

    manager._enqueue_backend_events([RuleEvent(event_type="person_enters_zone", camera_id="cam-a", track_id=1, zone_id="z")])

    assert len(manager.pipeline_contexts["cam-a"].backend_queue) == 1
    assert len(manager.pipeline_contexts["cam-b"].backend_queue) == 0


@pytest.mark.asyncio
async def test_graceful_shutdown_cancels_pipeline_tasks(monkeypatch) -> None:
    manager = WorkerManager(settings=Settings())

    manager.camera_manager.load_configured_cameras = lambda: 1
    manager.camera_manager.registry.cameras = {
        "cam-1": type("Cfg", (), {"camera_id": "cam-1", "camera_name": "cam-1", "enabled": True})()
    }
    manager.camera_manager.registry.enabled_configs = lambda: [manager.camera_manager.registry.cameras["cam-1"]]

    async def fake_start_all_workers() -> None:
        manager.camera_manager.registry.statuses["cam-1"] = CameraWorkerState.RUNNING

    async def fake_stop_all_workers() -> None:
        manager.camera_manager.registry.statuses["cam-1"] = CameraWorkerState.STOPPED

    async def fake_backend_start(*_args, **_kwargs) -> None:
        return None

    async def fake_backend_stop() -> None:
        return None

    monkeypatch.setattr(manager.camera_manager, "start_all_workers", fake_start_all_workers)
    monkeypatch.setattr(manager.camera_manager, "stop_all_workers", fake_stop_all_workers)
    monkeypatch.setattr(manager.backend_service, "start", fake_backend_start)
    monkeypatch.setattr(manager.backend_service, "stop", fake_backend_stop)

    await manager.start_all()
    assert "cam-1" in manager.pipeline_tasks

    await manager.stop_all()
    assert manager.pipeline_tasks == {}


def test_performance_metrics_exposed() -> None:
    manager = WorkerManager(settings=Settings())

    ctx = _CameraPipelineContext(camera_id="cam-1", frame_queue_size=5)
    ctx.metrics.capture_fps = 12.5
    ctx.metrics.inference_fps = 8.2
    ctx.metrics.display_fps = 15.1
    ctx.metrics.avg_capture_time_ms = 3.3
    ctx.metrics.dropped_frames = 4
    ctx.metrics.inference_dropped_frames = 2
    manager.pipeline_contexts["cam-1"] = ctx
    manager.inference_time_ms_by_camera["cam-1"] = deque([7.0, 9.0], maxlen=10)

    metrics = manager.performance_metrics("cam-1")
    assert "capture_fps" in metrics
    assert "inference_fps" in metrics
    assert "display_fps" in metrics
    assert "queue_depth" in metrics
    assert "dropped_frames" in metrics
    assert "avg_inference_time_ms" in metrics
    assert "avg_capture_time_ms" in metrics
    assert "cpu_usage_percent" in metrics
    assert "memory_usage_percent" in metrics
    assert "gpu_usage_percent" in metrics


@pytest.mark.asyncio
async def test_backend_stage_does_not_block_visualization() -> None:
    manager = WorkerManager(settings=Settings(frame_queue_size=3, display_fps=120))
    manager.camera_display_names["cam-1"] = "cam-1"
    context = _CameraPipelineContext(camera_id="cam-1", frame_queue_size=3)
    context.backend_queue = deque(maxlen=3)
    context.visualization_queue = deque(maxlen=3)

    manager.pipeline_contexts["cam-1"] = context

    called = {"backend": 0}

    def fake_enqueue(events):
        called["backend"] += len(events)

    manager.backend_service.enqueue_events = fake_enqueue

    event = RuleEvent(event_type="person_enters_zone", camera_id="cam-1", track_id=7, zone_id="z1")
    context.backend_queue.append([event])
    context.visualization_queue.append(
        _VisualizationStageItem(
            packet=_packet("cam-1", 1),
            detection_collection=DetectionCollection(camera_id="cam-1", frame_number=1, detections=[]),
            tracked=[],
            events=[event],
        )
    )

    backend_task = asyncio.create_task(manager._backend_stage("cam-1", context))
    viz_task = asyncio.create_task(manager._visualization_stage("cam-1", context))
    await asyncio.sleep(0.05)
    backend_task.cancel()
    viz_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await backend_task
    with pytest.raises(asyncio.CancelledError):
        await viz_task

    assert called["backend"] == 1
    assert manager.latest_annotated_frame("cam-1") is not None
