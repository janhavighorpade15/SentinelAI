from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
import logging
from pathlib import Path
from threading import Lock
from typing import Any

import cv2

from app.evidence.models import BufferedFrame

logger = logging.getLogger("evidence.recorder")


class CircularFrameBuffer:
    def __init__(self, max_frames: int) -> None:
        self.max_frames = max(1, int(max_frames))
        self._frames: deque[BufferedFrame] = deque(maxlen=self.max_frames)
        self._lock = Lock()

    def append(self, frame: BufferedFrame) -> None:
        with self._lock:
            self._frames.append(frame)

    def frames_in_range(self, start_time: datetime, end_time: datetime) -> list[BufferedFrame]:
        with self._lock:
            return [item for item in self._frames if start_time <= item.timestamp <= end_time]

    def latest(self) -> BufferedFrame | None:
        with self._lock:
            if not self._frames:
                return None
            return self._frames[-1]

    def size(self) -> int:
        with self._lock:
            return len(self._frames)

    def memory_bytes(self) -> int:
        total = 0
        with self._lock:
            for item in self._frames:
                if hasattr(item.frame, "nbytes"):
                    total += int(item.frame.nbytes)
        return total


@dataclass(slots=True)
class VideoRecorder:
    display_fps: int = 20
    min_video_bytes: int = 256
    codec_order: tuple[str, ...] = ("mp4v", "avc1", "MJPG", "XVID")

    @staticmethod
    def _effective_fps(frames: list[BufferedFrame], fallback_fps: int) -> float:
        if len(frames) < 2:
            return float(max(1, fallback_fps))
        total_seconds = (frames[-1].timestamp - frames[0].timestamp).total_seconds()
        if total_seconds <= 0:
            return float(max(1, fallback_fps))
        measured = (len(frames) - 1) / total_seconds
        return float(max(1.0, min(60.0, measured if measured > 0 else float(fallback_fps))))

    @staticmethod
    def _open_writer(path: Path, width: int, height: int, fps: float, codec: str) -> cv2.VideoWriter | None:
        writer = cv2.VideoWriter(
            str(path),
            cv2.VideoWriter_fourcc(*codec),
            float(max(1.0, fps)),
            (int(width), int(height)),
        )
        if writer.isOpened():
            return writer
        writer.release()
        return None

    def _validate_video_file(self, path: Path) -> bool:
        if not path.exists() or not path.is_file():
            return False
        if path.stat().st_size <= self.min_video_bytes:
            return False

        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            capture.release()
            return False

        try:
            frame_count = float(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
            fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
            ok, _frame = capture.read()
            duration = (frame_count / fps) if fps > 0 else 0.0
            return bool(ok and frame_count > 0 and duration > 0)
        finally:
            capture.release()

    def _write_with_codec(self, output_path: Path, frames: list[BufferedFrame], fps: float, codec: str) -> bool:
        first = frames[0].frame
        height = int(first.shape[0])
        width = int(first.shape[1])
        writer = self._open_writer(output_path, width=width, height=height, fps=fps, codec=codec)
        if writer is None:
            logger.warning("video_writer_open_failed", extra={"codec": codec, "path": str(output_path)})
            return False

        try:
            for item in frames:
                writer.write(item.frame)
        finally:
            writer.release()

        if self._validate_video_file(output_path):
            return True

        try:
            output_path.unlink(missing_ok=True)
        except OSError:
            pass
        logger.warning("video_validation_failed", extra={"codec": codec, "path": str(output_path)})
        return False

    def write_clip(self, output_path: Path, frames: list[BufferedFrame]) -> bool:
        if not frames:
            return False
        first = frames[0].frame
        if not hasattr(first, "shape"):
            return False
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fps = self._effective_fps(frames, self.display_fps)

        for codec in self.codec_order:
            if self._write_with_codec(output_path, frames, fps, codec):
                return True
        return False
