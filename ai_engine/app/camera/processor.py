from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import cv2

from app.camera.models import ProcessedFramePacket


class FrameProcessor:
    def __init__(self, width: int | None = None, height: int | None = None, color_format: str = "bgr") -> None:
        self.width = width
        self.height = height
        self.color_format = color_format.lower()

    def process(self, camera_id: str, frame_id: int, frame: Any) -> ProcessedFramePacket:
        processed = frame

        if self.width and self.height:
            processed = cv2.resize(processed, (self.width, self.height))

        if self.color_format == "rgb":
            processed = cv2.cvtColor(processed, cv2.COLOR_BGR2RGB)

        return ProcessedFramePacket(
            camera_id=camera_id,
            frame_id=frame_id,
            frame=processed,
            timestamp=datetime.now(UTC),
        )
