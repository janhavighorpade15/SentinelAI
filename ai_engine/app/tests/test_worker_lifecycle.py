import pytest

from app.camera.models import CameraWorkerState
from app.config.settings import Settings
from app.workers.manager import WorkerManager


@pytest.mark.asyncio
async def test_worker_manager_start_stop() -> None:
    manager = WorkerManager(settings=Settings())

    async def fake_start_all_workers() -> None:
        manager.camera_manager.registry.statuses["cam-1"] = CameraWorkerState.RUNNING

    async def fake_stop_all_workers() -> None:
        manager.camera_manager.registry.statuses["cam-1"] = CameraWorkerState.STOPPED

    manager.camera_manager.load_configured_cameras = lambda: 1
    manager.camera_manager.start_all_workers = fake_start_all_workers
    manager.camera_manager.stop_all_workers = fake_stop_all_workers
    manager.camera_manager.camera_count = lambda: 1

    await manager.start_all()
    assert manager.running_cameras() >= 1
    assert manager.running_workers() >= 1
    await manager.stop_all()
    assert manager.running_workers() == 0
