from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from typing import Any


@dataclass(slots=True)
class BufferedFrame:
    frame_id: int
    frame: Any
    timestamp: datetime


class FrameBuffer:
    def __init__(self, max_size: int) -> None:
        self.max_size = max(1, max_size)
        self._lock = Lock()
        self._queue: deque[BufferedFrame] = deque(maxlen=self.max_size)
        self._dropped_frames = 0

    def push(self, frame_id: int, frame: Any, timestamp: datetime | None = None) -> None:
        ts = timestamp or datetime.now(UTC)
        with self._lock:
            if len(self._queue) >= self.max_size:
                # Keep only the newest frames for low-latency streaming.
                self._queue.popleft()
            self._queue.append(BufferedFrame(frame_id=frame_id, frame=frame, timestamp=ts))

    def latest(self) -> BufferedFrame | None:
        with self._lock:
            if not self._queue:
                return None
            return self._queue[-1]

    def pop_oldest(self) -> BufferedFrame | None:
        with self._lock:
            if not self._queue:
                return None
            return self._queue.popleft()

    def size(self) -> int:
        with self._lock:
            return len(self._queue)

    def dropped_frames(self) -> int:
        with self._lock:
            return self._dropped_frames
