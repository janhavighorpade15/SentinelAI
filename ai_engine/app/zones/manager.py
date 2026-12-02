from __future__ import annotations

from app.tracking.base import Track
from app.tracking.models import TrackedDetection
from app.zones.geometry import point_in_polygon
from app.zones.models import Zone


class ZoneManager:
    def __init__(self, zones: list[Zone] | None = None) -> None:
        self.zones = zones or []

    def by_camera(self, camera_id: str) -> list[Zone]:
        return sorted(
            [zone for zone in self.zones if zone.camera_id == camera_id and zone.enabled],
            key=lambda item: item.priority,
            reverse=True,
        )

    def locate_point(self, camera_id: str, point: tuple[float, float]) -> list[Zone]:
        matched: list[Zone] = []
        for zone in self.by_camera(camera_id):
            if point_in_polygon(point, zone.polygon_points):
                matched.append(zone)
        return matched

    def evaluate_tracked(self, camera_id: str, tracked: list[TrackedDetection]) -> dict[int, list[Zone]]:
        result: dict[int, list[Zone]] = {}
        for det in tracked:
            result[det.track_id] = self.locate_point(camera_id, det.center_point)
        return result

    def evaluate(self, camera_id: str, tracks: list[Track]) -> list[dict[str, str]]:
        hits: list[dict[str, str]] = []
        for track in tracks:
            zones = self.locate_point(camera_id, track.center_point)
            for zone in zones:
                hits.append({"track_id": str(track.track_id), "zone_id": zone.zone_id})
        return hits

    def metrics_snapshot(self) -> dict[str, int]:
        return {"zones_loaded": len([zone for zone in self.zones if zone.enabled])}
