from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.detectors.base import DetectionCollection, DetectionResult
from app.tracking.bytetracker import ByteTracker



def _det(camera_id: str, frame: int, x1: float, y1: float, x2: float, y2: float, ts: datetime) -> DetectionResult:
    return DetectionResult(
        class_name="person",
        confidence=0.9,
        bounding_box=(x1, y1, x2, y2),
        center_point=((x1 + x2) / 2.0, (y1 + y2) / 2.0),
        timestamp=ts,
        camera_id=camera_id,
        frame_number=frame,
    )


@pytest.mark.asyncio
async def test_track_creation_and_update() -> None:
    tracker = ByteTracker(camera_id="cam-1", max_age=5, min_hits=2, iou_threshold=0.3)
    ts = datetime.now(UTC)

    c1 = DetectionCollection(camera_id="cam-1", frame_number=1, timestamp=ts, detections=[_det("cam-1", 1, 10, 10, 50, 90, ts)])
    t1 = await tracker.update(c1)
    assert len(t1) == 1
    first_id = t1[0].track_id
    assert t1[0].is_confirmed is False

    ts2 = ts + timedelta(milliseconds=40)
    c2 = DetectionCollection(camera_id="cam-1", frame_number=2, timestamp=ts2, detections=[_det("cam-1", 2, 12, 12, 52, 92, ts2)])
    t2 = await tracker.update(c2)
    assert len(t2) == 1
    assert t2[0].track_id == first_id
    assert t2[0].is_confirmed is True


@pytest.mark.asyncio
async def test_track_deletion_after_max_age() -> None:
    tracker = ByteTracker(camera_id="cam-1", max_age=2, min_hits=1, iou_threshold=0.3)
    ts = datetime.now(UTC)

    c1 = DetectionCollection(camera_id="cam-1", frame_number=1, timestamp=ts, detections=[_det("cam-1", 1, 10, 10, 50, 90, ts)])
    await tracker.update(c1)

    for frame in range(2, 6):
        ts = ts + timedelta(milliseconds=40)
        empty = DetectionCollection(camera_id="cam-1", frame_number=frame, timestamp=ts, detections=[])
        await tracker.update(empty)

    metrics = tracker.get_metrics()
    assert metrics.active_tracks == 0
    assert metrics.tracks_removed >= 1
