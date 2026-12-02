from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(slots=True)
class TrackedDetection:
    track_id: int
    camera_id: str
    class_name: str
    confidence: float
    bounding_box: tuple[float, float, float, float]
    center_point: tuple[float, float]
    velocity: tuple[float, float]
    first_seen: datetime
    last_seen: datetime
    age: int
    lost_frames: int
    is_confirmed: bool
    timestamp: datetime

    @property
    def label(self) -> str:
        return self.class_name

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        return self.bounding_box


@dataclass(slots=True)
class Track:
    track_id: int
    camera_id: str
    class_name: str
    confidence: float
    bounding_box: tuple[float, float, float, float]
    center_point: tuple[float, float]
    velocity: tuple[float, float] = (0.0, 0.0)
    first_seen: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_seen: datetime = field(default_factory=lambda: datetime.now(UTC))
    age: int = 1
    lost_frames: int = 0
    hits: int = 1
    is_confirmed: bool = False

    def to_tracked_detection(self, timestamp: datetime) -> TrackedDetection:
        return TrackedDetection(
            track_id=self.track_id,
            camera_id=self.camera_id,
            class_name=self.class_name,
            confidence=self.confidence,
            bounding_box=self.bounding_box,
            center_point=self.center_point,
            velocity=self.velocity,
            first_seen=self.first_seen,
            last_seen=self.last_seen,
            age=self.age,
            lost_frames=self.lost_frames,
            is_confirmed=self.is_confirmed,
            timestamp=timestamp,
        )


@dataclass
class TrackHistory:
    max_points: int = 50
    history: dict[int, deque[tuple[float, float]]] = field(default_factory=dict)

    def append(self, track_id: int, center_point: tuple[float, float]) -> None:
        points = self.history.setdefault(track_id, deque(maxlen=self.max_points))
        points.append(center_point)

    def get(self, track_id: int) -> list[tuple[float, float]]:
        points = self.history.get(track_id)
        if points is None:
            return []
        return list(points)

    def remove(self, track_id: int) -> None:
        self.history.pop(track_id, None)


@dataclass(slots=True)
class TrackingMetrics:
    active_tracks: int = 0
    lost_tracks: int = 0
    tracks_created: int = 0
    tracks_removed: int = 0
    tracking_fps: float = 0.0
