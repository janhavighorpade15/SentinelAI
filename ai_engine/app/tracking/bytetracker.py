from __future__ import annotations

from datetime import UTC, datetime
from time import perf_counter

from app.detectors.base import DetectionCollection, DetectionResult
from app.tracking.interfaces import TrackerInterface
from app.tracking.models import Track, TrackedDetection, TrackingMetrics


def _bbox_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    if inter_area <= 0:
        return 0.0

    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter_area
    if union <= 0:
        return 0.0
    return inter_area / union


def _center_from_bbox(bbox: tuple[float, float, float, float]) -> tuple[float, float]:
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


class ByteTracker(TrackerInterface):
    def __init__(
        self,
        camera_id: str,
        max_age: int,
        min_hits: int,
        iou_threshold: float,
    ) -> None:
        self.camera_id = camera_id
        self.max_age = max(1, max_age)
        self.min_hits = max(1, min_hits)
        self.iou_threshold = max(0.0, min(1.0, iou_threshold))

        self._tracks: dict[int, Track] = {}
        self._next_track_id = 1
        self._metrics = TrackingMetrics()

    async def update(self, collection: DetectionCollection) -> list[TrackedDetection]:
        start = perf_counter()
        timestamp = collection.timestamp or datetime.now(UTC)
        detections = [det for det in collection.detections if det.class_name.lower() == "person"]

        matches, unmatched_tracks, unmatched_detections = self._match(detections)

        for track_id, detection in matches:
            self._update_track(track_id, detection, timestamp)

        for detection in unmatched_detections:
            self._create_track(detection, timestamp)

        for track_id in unmatched_tracks:
            track = self._tracks.get(track_id)
            if track is None:
                continue
            track.age += 1
            track.lost_frames += 1
            track.last_seen = timestamp
            if track.lost_frames > self.max_age:
                self._tracks.pop(track_id, None)
                self._metrics.tracks_removed += 1

        active = [track for track in self._tracks.values() if track.lost_frames == 0]
        lost = [track for track in self._tracks.values() if track.lost_frames > 0]

        self._metrics.active_tracks = len(active)
        self._metrics.lost_tracks = len(lost)
        elapsed = max(1e-6, perf_counter() - start)
        self._metrics.tracking_fps = round(1.0 / elapsed, 2)

        return [track.to_tracked_detection(timestamp) for track in active]

    def get_metrics(self) -> TrackingMetrics:
        return self._metrics

    def reset(self) -> None:
        self._tracks.clear()
        self._next_track_id = 1
        self._metrics.active_tracks = 0
        self._metrics.lost_tracks = 0

    def _match(
        self,
        detections: list[DetectionResult],
    ) -> tuple[list[tuple[int, DetectionResult]], list[int], list[DetectionResult]]:
        candidate_track_ids = list(self._tracks.keys())
        unmatched_tracks = set(candidate_track_ids)
        unmatched_detection_indexes = set(range(len(detections)))
        scored_pairs: list[tuple[float, int, int]] = []

        for track_id in candidate_track_ids:
            track = self._tracks[track_id]
            for index, detection in enumerate(detections):
                score = _bbox_iou(track.bounding_box, detection.bounding_box)
                if score >= self.iou_threshold:
                    scored_pairs.append((score, track_id, index))

        scored_pairs.sort(key=lambda item: item[0], reverse=True)

        matches: list[tuple[int, DetectionResult]] = []
        for _score, track_id, index in scored_pairs:
            if track_id not in unmatched_tracks or index not in unmatched_detection_indexes:
                continue
            unmatched_tracks.remove(track_id)
            unmatched_detection_indexes.remove(index)
            matches.append((track_id, detections[index]))

        unmatched_detections = [detections[index] for index in sorted(unmatched_detection_indexes)]
        return matches, list(unmatched_tracks), unmatched_detections

    def _create_track(self, detection: DetectionResult, timestamp: datetime) -> None:
        track_id = self._next_track_id
        self._next_track_id += 1

        track = Track(
            track_id=track_id,
            camera_id=self.camera_id,
            class_name=detection.class_name,
            confidence=detection.confidence,
            bounding_box=detection.bounding_box,
            center_point=detection.center_point,
            velocity=(0.0, 0.0),
            first_seen=timestamp,
            last_seen=timestamp,
            age=1,
            lost_frames=0,
            hits=1,
            is_confirmed=self.min_hits <= 1,
        )
        self._tracks[track_id] = track
        self._metrics.tracks_created += 1

    def _update_track(self, track_id: int, detection: DetectionResult, timestamp: datetime) -> None:
        track = self._tracks[track_id]
        prev_center = track.center_point
        prev_seen = track.last_seen

        delta_t = max(1e-6, (timestamp - prev_seen).total_seconds())
        velocity = (
            (detection.center_point[0] - prev_center[0]) / delta_t,
            (detection.center_point[1] - prev_center[1]) / delta_t,
        )

        track.class_name = detection.class_name
        track.confidence = detection.confidence
        track.bounding_box = detection.bounding_box
        track.center_point = detection.center_point
        track.velocity = velocity
        track.last_seen = timestamp
        track.lost_frames = 0
        track.age += 1
        track.hits += 1
        track.is_confirmed = track.hits >= self.min_hits
