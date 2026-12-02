"""Camera connection service."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.camera_validator import CameraValidator, PlaceholderCameraValidator


@dataclass(slots=True)
class CameraConnectionResult:
    status: str
    detail: str | None = None


class CameraConnectionService:
    """Connection test service for future stream probes."""

    def __init__(self, validator: CameraValidator | None = None) -> None:
        self.validator = validator or PlaceholderCameraValidator()

    async def test_connection(self, rtsp_url: str, username: str | None = None, password: str | None = None, port: int | None = None) -> CameraConnectionResult:
        status, detail = await self.validator.validate_rtsp(rtsp_url, username=username, password=password, port=port)
        return CameraConnectionResult(status=status, detail=detail)