from __future__ import annotations

from typing import Any

import psutil

from app.camera.manager import CameraManager
from app.config.settings import Settings
from app.utils.gpu import get_gpu_status


class HealthService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def metrics(
        self,
        running_cameras: int,
        running_workers: int,
        backend_ok: bool,
        camera_manager: CameraManager,
        tracking_metrics: dict[str, int | float] | None = None,
        zone_metrics: dict[str, int] | None = None,
        rule_metrics: dict[str, int] | None = None,
        backend_metrics: dict[str, int | float | bool] | None = None,
    ) -> dict[str, Any]:
        process = psutil.Process()
        camera_metrics = camera_manager.aggregate_health()
        return {
            "running_cameras": running_cameras,
            "running_workers": running_workers,
            "memory_rss_mb": round(process.memory_info().rss / (1024 * 1024), 2),
            "cpu_percent": psutil.cpu_percent(interval=0.0),
            "gpu": get_gpu_status(self.settings.gpu_enabled),
            "backend_connectivity": backend_ok,
            "camera": camera_metrics,
            "tracking": tracking_metrics or {
                "active_tracks": 0,
                "lost_tracks": 0,
                "tracks_created": 0,
                "tracks_removed": 0,
                "tracking_fps": 0.0,
            },
            "zones": zone_metrics or {"zones_loaded": 0},
            "rules": rule_metrics or {
                "zones_loaded": 0,
                "events_generated": 0,
                "rule_evaluations": 0,
            },
            "backend": backend_metrics
            or {
                "pending_queue_size": 0,
                "events_sent": 0,
                "events_failed": 0,
                "retry_count": 0,
                "backend_status": "unknown",
            },
        }
