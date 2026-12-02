from __future__ import annotations

from datetime import UTC, datetime

from app.detectors.base import DetectionCollection, DetectionResult


def test_detection_result_fields_and_aliases() -> None:
    ts = datetime.now(UTC)
    detection = DetectionResult(
        class_name="person",
        confidence=0.92,
        bounding_box=(10.0, 20.0, 110.0, 220.0),
        center_point=(60.0, 120.0),
        timestamp=ts,
        camera_id="cam-1",
        frame_number=42,
    )

    assert detection.label == "person"
    assert detection.bbox == (10.0, 20.0, 110.0, 220.0)

    collection = DetectionCollection(camera_id="cam-1", frame_number=42, detections=[detection])
    assert len(collection.detections) == 1
    assert collection.detections[0].class_name == "person"
