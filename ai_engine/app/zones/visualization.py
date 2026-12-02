from __future__ import annotations

from typing import Any

import cv2

from app.rules.models import RuleEvent
from app.tracking.models import TrackedDetection
from app.zones.models import Zone


class ZoneVisualizer:
    def draw(
        self,
        frame: Any,
        zones: list[Zone],
        tracked_detections: list[TrackedDetection],
        current_zone_by_track: dict[int, str],
        events: list[RuleEvent],
    ) -> Any:
        for zone in zones:
            points = [(int(x), int(y)) for x, y in zone.polygon_points]
            if len(points) < 3:
                continue
            color = (0, 0, 255) if zone.zone_type.value == "restricted_area" else (0, 165, 255)
            for idx in range(len(points)):
                p1 = points[idx]
                p2 = points[(idx + 1) % len(points)]
                cv2.line(frame, p1, p2, color, 2, cv2.LINE_AA)
            cv2.putText(
                frame,
                f"{zone.zone_name}",
                points[0],
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
                cv2.LINE_AA,
            )

        for det in tracked_detections:
            zone_name = current_zone_by_track.get(det.track_id, "none")
            x1, y1, _, _ = det.bounding_box
            cv2.putText(
                frame,
                f"ID {det.track_id} zone:{zone_name}",
                (int(x1), max(0, int(y1) - 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 0),
                1,
                cv2.LINE_AA,
            )

        for idx, event in enumerate(events[-5:]):
            cv2.putText(
                frame,
                f"{event.event_type} z={event.zone_id} t={event.track_id}",
                (10, 24 + idx * 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        return frame
