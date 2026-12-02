from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import numpy as np
import pytest

from app.camera.models import ProcessedFramePacket
from app.config.settings import Settings
from app.detectors.base import DetectionCollection, DetectionResult
from app.tracking.models import TrackedDetection
from app.workers.manager import WorkerManager


@pytest.mark.asyncio
async def test_webcam_pipeline_auto_zone_entry_exit(monkeypatch) -> None:
    manager = WorkerManager(settings=Settings(heartbeat_interval_seconds=60))
    manager.camera_display_names["webcam"] = "Laptop Webcam"

    sent = []

    def capture_events(events):
        sent.extend(events)

    manager.backend_service.enqueue_events = capture_events
    manager.rule_engine.event_sink = capture_events

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    packets = [
        ProcessedFramePacket(camera_id="webcam", frame_id=1, frame=frame, timestamp=datetime.now(UTC)),
        ProcessedFramePacket(camera_id="webcam", frame_id=2, frame=frame, timestamp=datetime.now(UTC)),
    ]

    def fake_latest_frame(camera_id: str):
        if camera_id != "webcam":
            return None
        if packets:
            return packets.pop(0)
        return None

    async def fake_infer(frame, camera_id: str, frame_number: int):
        return DetectionCollection(
            camera_id=camera_id,
            frame_number=frame_number,
            timestamp=datetime.now(UTC),
            detections=[
                DetectionResult(
                    class_name="person",
                    confidence=0.9,
                    bounding_box=(220.0, 150.0, 320.0, 350.0),
                    center_point=(270.0, 250.0),
                    timestamp=datetime.now(UTC),
                    camera_id=camera_id,
                    frame_number=frame_number,
                )
            ],
            inference_time_ms=6.0,
            fps=20.0,
        )

    state = {"n": 0}

    async def fake_track(collection):
        state["n"] += 1
        center = (270.0, 250.0) if state["n"] == 1 else (10.0, 10.0)
        return [
            TrackedDetection(
                track_id=1,
                camera_id=collection.camera_id,
                class_name="person",
                confidence=0.9,
                bounding_box=(center[0] - 20.0, center[1] - 40.0, center[0] + 20.0, center[1] + 40.0),
                center_point=center,
                velocity=(0.0, 0.0),
                first_seen=datetime.now(UTC),
                last_seen=datetime.now(UTC),
                age=1,
                lost_frames=0,
                is_confirmed=True,
                timestamp=datetime.now(UTC),
            )
        ]

    monkeypatch.setattr(manager.camera_manager, "latest_frame", fake_latest_frame)
    monkeypatch.setattr(manager.inference_service, "run", fake_infer)
    monkeypatch.setattr(manager.tracking_manager, "track", fake_track)

    task = asyncio.create_task(manager._pipeline_loop("webcam"))
    await asyncio.sleep(0.12)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    event_types = [event.event_type for event in sent]
    assert "person_enters_zone" in event_types
    assert "person_exits_zone" in event_types
    assert manager.latest_annotated_frame("webcam") is not None
