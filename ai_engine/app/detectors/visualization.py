from __future__ import annotations

from typing import Any

import cv2

from app.detectors.base import DetectionCollection


class DetectionVisualizer:
    def __init__(self, box_color: tuple[int, int, int] = (0, 255, 0), text_color: tuple[int, int, int] = (255, 255, 255)) -> None:
        self.box_color = box_color
        self.text_color = text_color

    def draw(
        self,
        frame: Any,
        detection_collection: DetectionCollection,
        *,
        fps: float | None = None,
        camera_name: str | None = None,
    ) -> Any:
        for detection in detection_collection.detections:
            x1, y1, x2, y2 = detection.bounding_box
            pt1 = (int(x1), int(y1))
            pt2 = (int(x2), int(y2))
            cv2.rectangle(frame, pt1, pt2, self.box_color, 2)
            label = f"{detection.class_name} {detection.confidence:.2f}"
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

        overlay_lines: list[str] = []
        if camera_name:
            overlay_lines.append(f"Camera: {camera_name}")
        if fps is not None:
            overlay_lines.append(f"FPS: {fps:.2f}")

        for index, text in enumerate(overlay_lines):
            y = 24 + (index * 24)
            cv2.putText(frame, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)

        return frame
