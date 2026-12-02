from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2


class SnapshotManager:
    def __init__(self, jpeg_quality: int = 85) -> None:
        self.jpeg_quality = max(1, min(100, int(jpeg_quality)))

    def save(self, frame: Any, output_path: Path) -> bool:
        if frame is None or not hasattr(frame, "shape"):
            return False

        output_path.parent.mkdir(parents=True, exist_ok=True)
        ok, encoded = cv2.imencode(
            ".jpg",
            frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality],
        )
        if not ok:
            return False

        try:
            output_path.write_bytes(encoded.tobytes())
        except OSError:
            return False

        return output_path.exists() and output_path.stat().st_size > 0
