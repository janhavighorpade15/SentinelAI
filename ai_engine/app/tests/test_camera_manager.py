import json

import pytest

from app.camera.models import CameraWorkerState
from app.camera.manager import CameraManager
from app.config.settings import Settings


@pytest.mark.asyncio
async def test_camera_manager_add_remove() -> None:
    manager = CameraManager(settings=Settings())
    manager.add_camera("cam-1", "rtsp://a")
    assert manager.camera_count() == 1

    manager.remove_camera("cam-1")
    assert manager.camera_count() == 0


@pytest.mark.asyncio
async def test_camera_manager_load_and_start(tmp_path, monkeypatch) -> None:
    cameras_json = tmp_path / "cameras.json"
    cameras_json.write_text(
        json.dumps(
            {
                "cameras": [
                    {
                        "camera_id": "cam-json-1",
                        "source": "0",
                        "enabled": True,
                        "expected_fps": 8,
                        "resolution": "640x360",
                        "reconnect_delay_seconds": 1,
                        "frame_skip": 0,
                        "buffer_size": 4,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    manager = CameraManager(settings=Settings(cameras_config_file=str(cameras_json)))
    assert manager.load_configured_cameras() == 1

    async def fake_start(self) -> None:
        self._state = CameraWorkerState.RUNNING
        self.health_monitor.set_status(self.camera_id, CameraWorkerState.RUNNING)

    async def fake_stop(self) -> None:
        self._state = CameraWorkerState.STOPPED
        self.health_monitor.set_status(self.camera_id, CameraWorkerState.STOPPED)

    monkeypatch.setattr("app.camera.worker.CameraWorker.start", fake_start)
    monkeypatch.setattr("app.camera.worker.CameraWorker.stop", fake_stop)

    await manager.start_all_workers()
    stats = manager.aggregate_health()
    assert stats["total_cameras"] == 1

    await manager.stop_all_workers()
    stats = manager.aggregate_health()
    assert stats["online_cameras"] == 0
