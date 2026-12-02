import asyncio

import numpy as np
import pytest

from app.camera.health import CameraHealthMonitor
from app.camera.models import CameraStreamConfig, CameraWorkerState
from app.camera.reconnect import CameraReconnectManager
from app.camera.worker import CameraWorker


class _FakeCapture:
    def __init__(self, source):
        self.source = source
        self.count = 0
        self.opened = True

    def isOpened(self):
        return self.opened

    def read(self):
        self.count += 1
        if self.count <= 3:
            return True, np.zeros((16, 16, 3), dtype=np.uint8)
        return False, None

    def set(self, *_args):
        return True

    def release(self):
        self.opened = False


@pytest.mark.asyncio
async def test_camera_worker_reads_and_reconnects(monkeypatch) -> None:
    monkeypatch.setattr("app.camera.worker.cv2.VideoCapture", _FakeCapture)

    config = CameraStreamConfig(
        camera_id="cam-test",
        source="rtsp://example/stream",
        expected_fps=30,
        reconnect_delay_seconds=0.01,
        frame_skip=0,
        buffer_size=2,
        connect_timeout_seconds=0.5,
    )
    monitor = CameraHealthMonitor()
    reconnect = CameraReconnectManager(delay_seconds=0.01, max_delay_seconds=0.02)
    worker = CameraWorker(config=config, reconnect_manager=reconnect, health_monitor=monitor)

    await worker.start()
    await asyncio.sleep(0.1)

    latest = worker.latest_frame()
    stats = worker.stats()
    pre_stop_state = worker.state

    await worker.stop()

    assert latest is not None
    assert stats.frames_received > 0
    assert pre_stop_state in {CameraWorkerState.RUNNING, CameraWorkerState.RECONNECTING}
