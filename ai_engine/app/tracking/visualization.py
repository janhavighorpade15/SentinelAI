from __future__ import annotations

from typing import Any

import cv2

from app.tracking.models import TrackHistory, TrackedDetection


class TrackingVisualizer:
    def __init__(self, box_color: tuple[int, int, int] = (0, 128, 255), text_color: tuple[int, int, int] = (255, 255, 255)) -> None:
        self.box_color = box_color
        self.text_color = text_color

    def draw(
        self,
        frame: Any,
        tracked_detections: list[TrackedDetection],
        *,
        fps: float | None = None,
        draw_trajectory: bool = False,
        history: TrackHistory | None = None,
    ) -> Any:
        for det in tracked_detections:
            x1, y1, x2, y2 = det.bounding_box
            pt1 = (int(x1), int(y1))
            pt2 = (int(x2), int(y2))
            cv2.rectangle(frame, pt1, pt2, self.box_color, 2)

            label = f"ID {det.track_id} {det.class_name} {det.confidence:.2f}"
            cv2.putText(
                frame,
                label,
                (pt1[0], max(0, pt1[1] - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                self.text_color,
                2,
                cv2.LINE_AA,
            )

            if draw_trajectory and history is not None:
                points = history.get(det.track_id)
                for idx in range(1, len(points)):
                    p1 = (int(points[idx - 1][0]), int(points[idx - 1][1]))
                    p2 = (int(points[idx][0]), int(points[idx][1]))
                    cv2.line(frame, p1, p2, (0, 255, 255), 1, cv2.LINE_AA)

        if fps is not None:
            cv2.putText(frame, f"Tracking FPS: {fps:.2f}", (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)

        return frame
