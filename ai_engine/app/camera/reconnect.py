from __future__ import annotations

import asyncio


class CameraReconnectManager:
    def __init__(self, delay_seconds: float, max_delay_seconds: float = 60.0, backoff_factor: float = 2.0) -> None:
        self.delay_seconds = max(0.1, float(delay_seconds))
        self.max_delay_seconds = max(self.delay_seconds, float(max_delay_seconds))
        self.backoff_factor = max(1.0, float(backoff_factor))

    def next_delay(self, attempt: int) -> float:
        return min(self.max_delay_seconds, self.delay_seconds * (self.backoff_factor**max(0, attempt)))

    async def wait_before_retry(self, attempt: int) -> float:
        delay = self.next_delay(attempt)
        await asyncio.sleep(delay)
        return delay
