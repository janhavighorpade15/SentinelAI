from __future__ import annotations

import json

import numpy as np

from app.camera.config_loader import CameraConfigLoader
from app.camera.health import CameraHealthMonitor
from app.camera.models import CameraStreamConfig
from app.camera.reconnect import CameraReconnectManager
from app.camera.worker import CameraWorker
from app.config.settings import Settings
from app.workers.manager import WorkerManager
from app.zones.models import ZoneType


class _CaptureStub:
    calls: list[str | int] = []

    def __init__(self, source):
        _CaptureStub.calls.append(source)
        self._opened = True
        self.set_calls: list[tuple[int, float]] = []

    def isOpened(self):
        return self._opened

    def set(self, prop, value):
        self.set_calls.append((int(prop), float(value)))
        return True

    def release(self):
        self._opened = False


def test_camera_config_loader_supports_integer_webcam_source(tmp_path) -> None:
    config_path = tmp_path / "cameras.json"
    config_path.write_text(
        json.dumps(
            {
                "cameras": [
                    {
                        "camera_id": "webcam",
                        "camera_name": "Laptop Webcam",
                        "source": 0,
                        "enabled": True,
                    },
                    {
                        "camera_id": "rtsp-cam",
                        "source": "rtsp://example/stream",
                        "enabled": True,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    loader = CameraConfigLoader(settings=Settings(cameras_config_file=str(config_path)))
    cameras = loader.load()

    assert cameras[0].source == 0
    assert isinstance(cameras[0].source, int)
    assert cameras[0].camera_name == "Laptop Webcam"
    assert cameras[1].source == "rtsp://example/stream"


def test_camera_worker_uses_integer_webcam_capture(monkeypatch) -> None:
    _CaptureStub.calls = []
    monkeypatch.setattr("app.camera.worker.cv2.VideoCapture", _CaptureStub)
    monkeypatch.setattr("app.camera.worker.cv2.CAP_PROP_OPEN_TIMEOUT_MSEC", 1000, raising=False)

    worker = CameraWorker(
        config=CameraStreamConfig(camera_id="webcam", source=0),
        reconnect_manager=CameraReconnectManager(delay_seconds=0.01, max_delay_seconds=0.02),
        health_monitor=CameraHealthMonitor(),
    )

    capture = worker._open_capture()
    assert capture is not None
    assert _CaptureStub.calls == [0]


def test_demo_zone_auto_created_when_missing() -> None:
    manager = WorkerManager(settings=Settings())

    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    manager._ensure_demo_zone("webcam", frame)
    zones = manager.zone_manager.by_camera("webcam")

    assert len(zones) == 1
    assert zones[0].zone_type == ZoneType.RESTRICTED_AREA

    x0, y0 = zones[0].polygon_points[0]
    x1, _ = zones[0].polygon_points[1]
    _, y1 = zones[0].polygon_points[2]
    zone_area = float((x1 - x0) * (y1 - y0))
    frame_area = float(frame.shape[1] * frame.shape[0])
    ratio = zone_area / frame_area

    assert 0.35 <= ratio <= 0.45
