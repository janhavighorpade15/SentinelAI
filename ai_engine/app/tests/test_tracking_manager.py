from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.config.settings import Settings
from app.detectors.base import DetectionCollection, DetectionResult
from app.tracking.manager import TrackingManager


@pytest.mark.asyncio
async def test_tracking_manager_per_camera_independent_trackers() -> None:
    manager = TrackingManager(settings=Settings(track_min_hits=1))
    ts = datetime.now(UTC)

    c1 = DetectionCollection(
        camera_id="cam-a",
        frame_number=1,
        timestamp=ts,
        detections=[
            DetectionResult(
                class_name="person",
                confidence=0.8,
                bounding_box=(10.0, 10.0, 50.0, 90.0),
                center_point=(30.0, 50.0),
                timestamp=ts,
                camera_id="cam-a",
                frame_number=1,
            )
        ],
    )
    c2 = DetectionCollection(
        camera_id="cam-b",
        frame_number=1,
        timestamp=ts,
        detections=[
            DetectionResult(
                class_name="person",
                confidence=0.8,
                bounding_box=(100.0, 10.0, 140.0, 90.0),
                center_point=(120.0, 50.0),
                timestamp=ts,
                camera_id="cam-b",
                frame_number=1,
            )
        ],
    )

    t1 = await manager.track(c1)
    t2 = await manager.track(c2)

    assert len(t1) == 1
    assert len(t2) == 1
    assert t1[0].track_id == 1
    assert t2[0].track_id == 1

    metrics = manager.metrics_snapshot()
    assert metrics["active_tracks"] == 2
