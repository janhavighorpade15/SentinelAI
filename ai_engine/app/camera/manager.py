from __future__ import annotations

from app.camera.config_loader import CameraConfigLoader
from app.camera.health import CameraHealthMonitor
from app.camera.models import CameraStats, CameraStreamConfig, CameraWorkerState, ProcessedFramePacket
from app.camera.reconnect import CameraReconnectManager
from app.camera.registry import CameraRegistry
from app.camera.worker import CameraWorker
from app.config.settings import Settings
from app.logging.logger import get_logger

logger = get_logger("camera.manager")


class CameraManager:
    def __init__(self, settings: Settings, registry: CameraRegistry | None = None) -> None:
        self.settings = settings
        self.registry = registry or CameraRegistry()
        self.health_monitor = CameraHealthMonitor()
        self.reconnect_manager = CameraReconnectManager(
            delay_seconds=settings.reconnect_delay_seconds,
            max_delay_seconds=settings.reconnect_max_delay_seconds,
            backoff_factor=settings.reconnect_backoff_factor,
        )
        self.config_loader = CameraConfigLoader(settings=settings)

    def load_configured_cameras(self) -> int:
        configs = self.config_loader.load()
        if not configs:
            configs = [
                CameraStreamConfig(
                    camera_id="cam-1",
                    source=0,
                    camera_name="Camera 1",
                    expected_fps=float(self.settings.max_capture_fps),
                    reconnect_delay_seconds=float(self.settings.reconnect_delay_seconds),
                    frame_skip=self.settings.frame_skip,
                    buffer_size=self.settings.frame_queue_size,
                    connect_timeout_seconds=float(self.settings.camera_timeout_seconds),
                )
            ]

        self.registry.register_many(configs)
        for config in configs:
            self.health_monitor.ensure(config.camera_id)
        return len(configs)

    async def start_all_workers(self) -> None:
        for config in self.registry.enabled_configs():
            await self.start_worker(config.camera_id)

    async def stop_all_workers(self) -> None:
        for camera_id in list(self.registry.list_ids()):
            await self.stop_worker(camera_id)

    async def start_worker(self, camera_id: str) -> None:
        config = self.registry.get(camera_id)
        if config is None:
            logger.warning("camera_missing_for_start", extra={"camera_id": camera_id})
            return

        existing = self.registry.get_worker(camera_id)
        if isinstance(existing, CameraWorker) and existing.is_running:
            return

        self.registry.set_status(camera_id, CameraWorkerState.STARTING)
        self.health_monitor.set_status(camera_id, CameraWorkerState.STARTING)
        worker = CameraWorker(
            config=config,
            reconnect_manager=self.reconnect_manager,
            health_monitor=self.health_monitor,
        )
        self.registry.attach_worker(camera_id, worker)
        await worker.start()
        self.registry.set_status(camera_id, worker.state)
        logger.info("camera_worker_started", extra={"camera_id": camera_id, "source": str(config.source)})

    async def stop_worker(self, camera_id: str) -> None:
        worker = self.registry.get_worker(camera_id)
        if isinstance(worker, CameraWorker):
            await worker.stop()
        self.registry.set_status(camera_id, CameraWorkerState.STOPPED)

    async def restart_worker(self, camera_id: str) -> None:
        await self.stop_worker(camera_id)
        await self.start_worker(camera_id)

    async def restart_failed_workers(self) -> None:
        for camera_id in self.registry.list_ids():
            worker = self.registry.get_worker(camera_id)
            status = self.registry.statuses.get(camera_id, CameraWorkerState.STOPPED)
            if status == CameraWorkerState.FAILED or not isinstance(worker, CameraWorker) or not worker.is_running:
                await self.start_worker(camera_id)

    def add_camera(self, camera_id: str, source: str | int) -> None:
        config = CameraStreamConfig(
            camera_id=camera_id,
            source=source,
            camera_name=camera_id,
            expected_fps=float(self.settings.max_capture_fps),
            reconnect_delay_seconds=float(self.settings.reconnect_delay_seconds),
            frame_skip=self.settings.frame_skip,
            buffer_size=self.settings.frame_queue_size,
            connect_timeout_seconds=float(self.settings.camera_timeout_seconds),
        )
        self.registry.register(config)
        self.health_monitor.ensure(camera_id)

    def remove_camera(self, camera_id: str) -> None:
        self.registry.remove(camera_id)

    def camera_count(self) -> int:
        return len(self.registry.cameras)

    def latest_frame(self, camera_id: str) -> ProcessedFramePacket | None:
        worker = self.registry.get_worker(camera_id)
        if isinstance(worker, CameraWorker):
            return worker.latest_frame()
        return None

    def get_stats(self, camera_id: str) -> CameraStats | None:
        if camera_id in self.health_monitor.stats:
            return self.health_monitor.stats[camera_id]
        return None

    def aggregate_health(self) -> dict[str, float | int]:
        return self.health_monitor.aggregate()
