from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import numpy as np
import pytest

from app.camera.models import ProcessedFramePacket
from app.config.settings import Settings
from app.detectors.base import DetectionCollection, DetectionResult
from app.rules.engine import RuleEngine
from app.rules.manager import RuleManager
from app.rules.models import RuleEvent
from app.tracking.models import TrackedDetection
from app.workers.manager import WorkerManager
from app.zones.manager import ZoneManager
from app.zones.models import Zone


@pytest.mark.asyncio
async def test_pipeline_camera_to_backend(monkeypatch) -> None:
    manager = WorkerManager(settings=Settings(heartbeat_interval_seconds=60))

    sent_events: list[list[RuleEvent]] = []

    manager.backend_service.enqueue_events = lambda events: sent_events.append(list(events))
    manager.rule_engine = RuleEngine(zone_manager=ZoneManager([Zone(
        zone_id="z1",
        zone_name="Restricted",
        camera_id="cam-1",
        polygon_points=[(0, 0), (200, 0), (200, 200), (0, 200)],
        zone_type="restricted_area",
        priority=10,
    )]), rule_manager=RuleManager(), event_sink=manager.backend_service.enqueue_events)

    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    packet = ProcessedFramePacket(camera_id="cam-1", frame_id=1, frame=frame, timestamp=datetime.now(UTC))

    state = {"calls": 0}

    def fake_latest_frame(camera_id: str):
        if camera_id != "cam-1":
            return None
        state["calls"] += 1
        return packet if state["calls"] == 1 else None

    async def fake_infer(frame, camera_id: str, frame_number: int):
        return DetectionCollection(
            camera_id=camera_id,
            frame_number=frame_number,
            timestamp=datetime.now(UTC),
            detections=[
                DetectionResult(
                    class_name="person",
                    confidence=0.95,
                    bounding_box=(40.0, 40.0, 90.0, 140.0),
                    center_point=(65.0, 90.0),
                    timestamp=datetime.now(UTC),
                    camera_id=camera_id,
                    frame_number=frame_number,
                )
            ],
            inference_time_ms=5.0,
            fps=30.0,
        )

    async def fake_track(collection):
        return [
            TrackedDetection(
                track_id=1,
                camera_id=collection.camera_id,
                class_name="person",
                confidence=0.95,
                bounding_box=(40.0, 40.0, 90.0, 140.0),
                center_point=(65.0, 90.0),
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

    task = asyncio.create_task(manager._pipeline_loop("cam-1"))
    await asyncio.sleep(0.08)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert sent_events
    assert sent_events[0][0].camera_id == "cam-1"
    assert manager.latest_annotated_frame("cam-1") is not None
