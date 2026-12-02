from __future__ import annotations

from app.config.settings import Settings
from app.detectors.base import DetectionCollection, DetectionResult
from app.tracking.factory import TrackerFactory
from app.tracking.interfaces import TrackerInterface
from app.tracking.models import TrackHistory, TrackedDetection, TrackingMetrics


class TrackingManager:
    def __init__(self, settings: Settings, tracker_factory: type[TrackerFactory] = TrackerFactory) -> None:
        self.settings = settings
        self.tracker_factory = tracker_factory
        self.trackers: dict[str, TrackerInterface] = {}
        self.history_by_camera: dict[str, TrackHistory] = {}

    async def track(self, collection_or_detections: DetectionCollection | list[DetectionResult]) -> list[TrackedDetection]:
        if isinstance(collection_or_detections, DetectionCollection):
            collection = collection_or_detections
        else:
            camera_id = collection_or_detections[0].camera_id if collection_or_detections else "unknown"
            frame_number = collection_or_detections[0].frame_number if collection_or_detections else 0
            collection = DetectionCollection(
                camera_id=camera_id,
                frame_number=frame_number,
                detections=collection_or_detections,
            )

        tracker = self._get_or_create_tracker(collection.camera_id)
        history = self.history_by_camera.setdefault(collection.camera_id, TrackHistory(max_points=self.settings.track_buffer))

        tracked = await tracker.update(collection)
        for item in tracked:
            history.append(item.track_id, item.center_point)
        return tracked

    def metrics_snapshot(self) -> dict[str, int | float]:
        active = 0
        lost = 0
        created = 0
        removed = 0
        fps_values: list[float] = []
        for tracker in self.trackers.values():
            metrics = tracker.get_metrics()
            active += metrics.active_tracks
            lost += metrics.lost_tracks
            created += metrics.tracks_created
            removed += metrics.tracks_removed
            if metrics.tracking_fps > 0:
                fps_values.append(metrics.tracking_fps)
        return {
            "active_tracks": active,
            "lost_tracks": lost,
            "tracks_created": created,
            "tracks_removed": removed,
            "tracking_fps": round(sum(fps_values) / len(fps_values), 2) if fps_values else 0.0,
        }

    def reset_camera(self, camera_id: str) -> None:
        tracker = self.trackers.get(camera_id)
        if tracker is not None:
            tracker.reset()
        self.history_by_camera.pop(camera_id, None)

    def _get_or_create_tracker(self, camera_id: str) -> TrackerInterface:
        tracker = self.trackers.get(camera_id)
        if tracker is None:
            tracker = self.tracker_factory.create(camera_id, self.settings)
            self.trackers[camera_id] = tracker
        return tracker
