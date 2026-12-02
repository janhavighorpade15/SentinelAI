from __future__ import annotations

import asyncio

import pytest

from app.backend_client.service import BackendCommunicationService
from app.config.settings import Settings
from app.rules.models import RuleEvent


class _FlakyBackendClient:
    def __init__(self) -> None:
        self.calls = 0

    async def post_events(self, payload):
        self.calls += 1
        return self.calls >= 2

    async def get_backend_health(self):
        return {"status": "ok"}

    async def post_heartbeat(self, payload):
        return True

    async def post_snapshots(self, payload):
        return True

    async def post_videos(self, payload):
        return True

    async def close(self):
        return None


class _AlwaysFailBackendClient:
    async def post_events(self, payload):
        return False

    async def get_backend_health(self):
        return {"status": "error"}

    async def post_heartbeat(self, payload):
        return False

    async def post_snapshots(self, payload):
        return False

    async def post_videos(self, payload):
        return False

    async def close(self):
        return None


@pytest.mark.asyncio
async def test_retry_then_success_updates_metrics() -> None:
    service = BackendCommunicationService(
        settings=Settings(max_retries=3, retry_delay=0.05, heartbeat_interval_seconds=60),
        backend_client=_FlakyBackendClient(),
    )

    await service.start()
    service.enqueue_events([RuleEvent(event_type="person_enters_zone", camera_id="cam-1", track_id=1, zone_id="z1")])
    await asyncio.sleep(0.25)
    metrics = service.metrics_snapshot()
    await service.stop()

    assert metrics["events_sent"] >= 1
    assert metrics["retry_count"] >= 1


@pytest.mark.asyncio
async def test_dead_letter_after_max_retries() -> None:
    service = BackendCommunicationService(
        settings=Settings(max_retries=1, retry_delay=0.02, heartbeat_interval_seconds=60),
        backend_client=_AlwaysFailBackendClient(),
    )

    await service.start()
    service.enqueue_events([RuleEvent(event_type="person_exits_zone", camera_id="cam-1", track_id=1, zone_id="z1")])
    await asyncio.sleep(0.2)
    dead_letters = service.dead_letter_queue.size()
    metrics = service.metrics_snapshot()
    await service.stop()

    assert dead_letters >= 1
    assert metrics["events_failed"] >= 1
