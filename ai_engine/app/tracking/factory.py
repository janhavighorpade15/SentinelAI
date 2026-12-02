from __future__ import annotations

from app.config.settings import Settings
from app.tracking.bytetracker import ByteTracker
from app.tracking.interfaces import TrackerInterface


class TrackerFactory:
    @staticmethod
    def create(camera_id: str, settings: Settings) -> TrackerInterface:
        tracker_type = settings.tracker_type.lower().strip()
        if tracker_type != "bytetrack":
            raise ValueError(f"Unsupported tracker type: {settings.tracker_type}")
        return ByteTracker(
            camera_id=camera_id,
            max_age=settings.track_max_age,
            min_hits=settings.track_min_hits,
            iou_threshold=settings.track_iou_threshold,
        )
