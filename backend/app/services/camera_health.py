"""Camera health calculations."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.camera import Camera, CameraHealthStatus, CameraStatus
from app.schemas.camera import CameraHealthResponse, CameraStatusResponse
from app.services.camera_connection import CameraConnectionResult


@dataclass(slots=True)
class CameraHealthSnapshot:
    health_percentage: int
    health_level: CameraHealthStatus
    connection_status: str
    last_heartbeat: object | None
    stream_status: str
    configuration_status: str


class CameraHealthService:
    """Compute camera health based on stored configuration and probe results."""

    def build_status_response(self, camera: Camera) -> CameraStatusResponse:
        return CameraStatusResponse(
            camera_id=camera.id,
            camera_code=camera.camera_code,
            name=camera.name,
            status=camera.status,
            last_seen=camera.last_seen,
            health_score=camera.health_score,
            health_status=camera.health_status,
            is_active=camera.is_active,
            is_recording=camera.is_recording,
        )

    def calculate_health(self, camera: Camera, connection_result: CameraConnectionResult | None = None) -> CameraHealthSnapshot:
        connection_status = connection_result.status if connection_result else ("connected" if camera.status == CameraStatus.ONLINE else "unknown")
        stream_status = "online" if camera.status == CameraStatus.ONLINE else "offline"
        configuration_status = "ok" if camera.camera_code and camera.ip_address and camera.rtsp_url else "warning"

        percentage = 100
        if connection_status != "connected":
            percentage -= 40
        if stream_status != "online":
            percentage -= 25
        if configuration_status != "ok":
            percentage -= 20
        if not camera.is_active:
            percentage -= 15
        percentage = max(min(percentage, 100), 0)

        if percentage >= 80:
            level = CameraHealthStatus.HEALTHY
        elif percentage >= 50:
            level = CameraHealthStatus.WARNING
        else:
            level = CameraHealthStatus.CRITICAL

        return CameraHealthSnapshot(
            health_percentage=percentage,
            health_level=level,
            connection_status=connection_status,
            last_heartbeat=camera.last_seen,
            stream_status=stream_status,
            configuration_status=configuration_status,
        )

    def build_health_response(self, camera: Camera, connection_result: CameraConnectionResult | None = None) -> CameraHealthResponse:
        snapshot = self.calculate_health(camera, connection_result)
        return CameraHealthResponse(
            camera_id=camera.id,
            connection_status=snapshot.connection_status,
            last_heartbeat=snapshot.last_heartbeat,
            stream_status=snapshot.stream_status,
            configuration_status=snapshot.configuration_status,
            health_percentage=snapshot.health_percentage,
            health_level=snapshot.health_level,
        )