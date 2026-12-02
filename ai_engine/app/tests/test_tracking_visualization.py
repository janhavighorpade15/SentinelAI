from __future__ import annotations

from datetime import UTC, datetime

import numpy as np

from app.tracking.models import TrackHistory, TrackedDetection
from app.tracking.visualization import TrackingVisualizer


def test_tracking_visualization_draws_track_labels() -> None:
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    ts = datetime.now(UTC)
    detections = [
        TrackedDetection(
            track_id=7,
            camera_id="cam-1",
            class_name="person",
            confidence=0.9,
            bounding_box=(20.0, 20.0, 80.0, 90.0),
            center_point=(50.0, 55.0),
            velocity=(1.0, 0.5),
            first_seen=ts,
            last_seen=ts,
            age=4,
            lost_frames=0,
            is_confirmed=True,
            timestamp=ts,
        )
    ]

    history = TrackHistory(max_points=10)
    history.append(7, (45.0, 50.0))
    history.append(7, (50.0, 55.0))

    visualizer = TrackingVisualizer()
    out = visualizer.draw(frame, detections, fps=25.0, draw_trajectory=True, history=history)

    assert out.shape == frame.shape
    assert int(out.sum()) > 0
