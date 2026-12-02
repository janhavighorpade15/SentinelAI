from __future__ import annotations

import contextlib
import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(slots=True)
class StreamFrameState:
    frame_bytes: bytes = b""
    metadata: dict[str, Any] = field(default_factory=dict)
    updated_at: datetime | None = None
    sequence: int = 0


class LiveStreamManager:
    def __init__(self) -> None:
        self._states: dict[str, StreamFrameState] = defaultdict(StreamFrameState)
        self._subscribers: dict[str, set[asyncio.Queue[bytes]]] = defaultdict(set)

    def publish_frame(self, camera_code: str, frame_bytes: bytes, metadata: dict[str, Any] | None = None) -> None:
        state = self._states[camera_code]
        state.frame_bytes = frame_bytes
        state.metadata = metadata or {}
        state.updated_at = datetime.now(UTC)
        state.sequence += 1

        for queue in list(self._subscribers.get(camera_code, set())):
            with contextlib.suppress(asyncio.QueueFull):
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(frame_bytes)

    def latest_state(self, camera_code: str) -> StreamFrameState:
        return self._states[camera_code]

    def subscribe(self, camera_code: str) -> asyncio.Queue[bytes]:
        queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=1)
        state = self._states.get(camera_code)
        if state is not None and state.frame_bytes:
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(state.frame_bytes)
        self._subscribers[camera_code].add(queue)
        return queue

    def unsubscribe(self, camera_code: str, queue: asyncio.Queue[bytes]) -> None:
        subscribers = self._subscribers.get(camera_code)
        if subscribers is None:
            return
        subscribers.discard(queue)
        if not subscribers:
            self._subscribers.pop(camera_code, None)
