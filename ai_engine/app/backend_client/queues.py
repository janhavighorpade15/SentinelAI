from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from heapq import heappop, heappush
from typing import Any


@dataclass(slots=True)
class PendingItem:
    event_payload: dict[str, Any]
    attempt: int = 0
    next_retry_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class RetryQueue:
    def __init__(self) -> None:
        self._heap: list[tuple[float, int, PendingItem]] = []
        self._sequence = 0

    def schedule(self, item: PendingItem, delay_seconds: float) -> None:
        self._sequence += 1
        due_time = datetime.now(UTC) + timedelta(seconds=max(0.0, delay_seconds))
        item.next_retry_at = due_time
        heappush(self._heap, (due_time.timestamp(), self._sequence, item))

    def pop_ready(self) -> list[PendingItem]:
        now = datetime.now(UTC).timestamp()
        ready: list[PendingItem] = []
        while self._heap and self._heap[0][0] <= now:
            _ts, _seq, item = heappop(self._heap)
            ready.append(item)
        return ready

    def size(self) -> int:
        return len(self._heap)


class OfflineQueue:
    def __init__(self) -> None:
        self._items: deque[PendingItem] = deque()

    def enqueue(self, item: PendingItem) -> None:
        self._items.append(item)

    def pop_all(self) -> list[PendingItem]:
        items = list(self._items)
        self._items.clear()
        return items

    def size(self) -> int:
        return len(self._items)


class DeadLetterQueue:
    def __init__(self, max_size: int = 5000) -> None:
        self._items: deque[PendingItem] = deque(maxlen=max_size)

    def add(self, item: PendingItem) -> None:
        self._items.append(item)

    def size(self) -> int:
        return len(self._items)


@dataclass(slots=True)
class TransmissionMetrics:
    pending_queue_size: int = 0
    events_sent: int = 0
    events_failed: int = 0
    retry_count: int = 0
    backend_online: bool = True
