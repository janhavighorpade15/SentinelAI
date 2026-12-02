"""Camera validation abstractions."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.utils.rtsp import is_valid_rtsp_url


class CameraValidator(ABC):
    """Abstract camera validation service."""

    @abstractmethod
    async def validate_rtsp(self, rtsp_url: str, username: str | None = None, password: str | None = None, port: int | None = None) -> tuple[str, str | None]:
        """Validate camera connectivity parameters and return a status/detail tuple."""


class PlaceholderCameraValidator(CameraValidator):
    """Placeholder implementation that can later delegate to OpenCV or another probe."""

    async def validate_rtsp(self, rtsp_url: str, username: str | None = None, password: str | None = None, port: int | None = None) -> tuple[str, str | None]:
        if not is_valid_rtsp_url(rtsp_url):
            return "invalid_url", "RTSP URL is not valid"

        normalized = rtsp_url.lower()
        if any(marker in normalized for marker in ("timeout", "slow", "hang")):
            return "timeout", "Connection timed out"
        if any(marker in normalized for marker in ("unreachable", "offline", "down")):
            return "camera_unreachable", "Camera is unreachable"
        if username == "invalid" or password == "invalid":
            return "authentication_failed", "Authentication failed"

        return "connected", "Connection validated by placeholder probe"