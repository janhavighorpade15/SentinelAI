from __future__ import annotations

from datetime import UTC, datetime

import numpy as np

from app.detectors.base import DetectionCollection, DetectionResult
from app.detectors.visualization import DetectionVisualizer


def test_visualization_draws_annotations() -> None:
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    detection = DetectionResult(
        class_name="person",
        confidence=0.88,
        bounding_box=(20.0, 20.0, 80.0, 90.0),
        center_point=(50.0, 55.0),
        timestamp=datetime.now(UTC),
        camera_id="cam-1",
        frame_number=1,
    )
    collection = DetectionCollection(camera_id="cam-1", frame_number=1, detections=[detection])

    visualizer = DetectionVisualizer()
    output = visualizer.draw(frame, collection, fps=12.5, camera_name="cam-1")

    assert output.shape == frame.shape
    assert int(output.sum()) > 0
