from __future__ import annotations

import asyncio

import pytest

from app.backend_client.service import BackendCommunicationService
from app.config.settings import Settings


class _FakeBackendClient:
    def __init__(self) -> None:
        self.heartbeats: list[dict] = []

    async def post_events(self, payload):
        return True

    async def get_backend_health(self):
        return {"status": "ok"}

    async def post_heartbeat(self, payload):
        self.heartbeats.append(payload)
        return True

    async def post_snapshots(self, payload):
        return True

    async def post_videos(self, payload):
        return True

    async def close(self):
        return None


@pytest.mark.asyncio
async def test_heartbeat_sends_periodically() -> None:
    fake = _FakeBackendClient()
    settings = Settings(heartbeat_interval_seconds=1)
    service = BackendCommunicationService(settings=settings, backend_client=fake)

    await service.start(heartbeat_provider=lambda: {"status": "ok"})
    await asyncio.sleep(1.2)
    await service.stop()

    assert len(fake.heartbeats) >= 1
