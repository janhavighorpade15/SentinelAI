from app.camera.health import CameraHealthMonitor
from app.camera.models import CameraWorkerState


def test_health_monitor_aggregate() -> None:
    monitor = CameraHealthMonitor()

    monitor.set_status("cam-1", CameraWorkerState.RUNNING)
    monitor.record_frame("cam-1")
    monitor.record_drop("cam-1", 3)
    monitor.record_reconnect("cam-1")

    monitor.set_status("cam-2", CameraWorkerState.FAILED)

    data = monitor.aggregate()
    assert data["total_cameras"] == 2
    assert data["online_cameras"] == 1
    assert data["offline_cameras"] == 1
    assert data["dropped_frames"] == 3
    assert data["reconnect_count"] == 1
