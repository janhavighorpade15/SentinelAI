from __future__ import annotations

from dataclasses import dataclass, field

from app.camera.models import CameraStats, CameraStreamConfig, CameraWorkerState


@dataclass
class CameraRegistry:
    cameras: dict[str, CameraStreamConfig] = field(default_factory=dict)
    worker_map: dict[str, object] = field(default_factory=dict)
    statuses: dict[str, CameraWorkerState] = field(default_factory=dict)
    stats: dict[str, CameraStats] = field(default_factory=dict)

    def register(self, config: CameraStreamConfig) -> None:
        self.cameras[config.camera_id] = config
        self.statuses.setdefault(config.camera_id, CameraWorkerState.STOPPED)
        self.stats.setdefault(config.camera_id, CameraStats(camera_id=config.camera_id))

    def register_many(self, configs: list[CameraStreamConfig]) -> None:
        for config in configs:
            self.register(config)

    def attach_worker(self, camera_id: str, worker: object) -> None:
        self.worker_map[camera_id] = worker

    def remove(self, camera_id: str) -> None:
        self.cameras.pop(camera_id, None)
        self.worker_map.pop(camera_id, None)
        self.statuses.pop(camera_id, None)
        self.stats.pop(camera_id, None)

    def set_status(self, camera_id: str, status: CameraWorkerState) -> None:
        self.statuses[camera_id] = status
        stat = self.stats.get(camera_id)
        if stat is not None:
            stat.status = status

    def update_stats(self, camera_id: str, stat: CameraStats) -> None:
        self.stats[camera_id] = stat
        self.statuses[camera_id] = stat.status

    def list_ids(self) -> list[str]:
        return list(self.cameras.keys())

    def enabled_configs(self) -> list[CameraStreamConfig]:
        return [config for config in self.cameras.values() if config.enabled]

    def get(self, camera_id: str) -> CameraStreamConfig | None:
        return self.cameras.get(camera_id)

    def get_worker(self, camera_id: str) -> object | None:
        return self.worker_map.get(camera_id)
