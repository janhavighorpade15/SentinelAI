from app.config.settings import Settings
from app.health.service import HealthService


class _CameraManager:
    def aggregate_health(self):
        return {"total_cameras": 2, "online_cameras": 2, "offline_cameras": 0}


def test_health_metrics_include_backend_comm() -> None:
    service = HealthService(settings=Settings())
    payload = service.metrics(
        running_cameras=2,
        running_workers=2,
        backend_ok=True,
        camera_manager=_CameraManager(),
        tracking_metrics={"active_tracks": 2, "lost_tracks": 0, "tracks_created": 2, "tracks_removed": 0, "tracking_fps": 24.5},
        zone_metrics={"zones_loaded": 4},
        rule_metrics={"zones_loaded": 4, "events_generated": 12, "rule_evaluations": 30},
        backend_metrics={"pending_queue_size": 1, "events_sent": 10, "events_failed": 1, "retry_count": 3, "backend_status": "online"},
    )

    assert payload["backend"]["events_sent"] == 10
    assert payload["backend"]["pending_queue_size"] == 1
