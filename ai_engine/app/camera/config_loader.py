from __future__ import annotations

import json
from pathlib import Path

from app.camera.models import CameraStreamConfig
from app.config.settings import Settings


class CameraConfigLoader:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def load(self) -> list[CameraStreamConfig]:
        config_path = self.settings.cameras_config_path
        if not config_path.exists():
            return []

        payload = json.loads(config_path.read_text(encoding="utf-8"))
        items = payload.get("cameras", payload if isinstance(payload, list) else [])

        cameras: list[CameraStreamConfig] = []
        for item in items:
            source = self._parse_source(item.get("source", item.get("rtsp_url", "")))

            width, height = self._resolve_resolution(item)
            cameras.append(
                CameraStreamConfig(
                    camera_id=item["camera_id"],
                    source=source,
                    camera_name=str(item.get("camera_name", item["camera_id"])),
                    enabled=bool(item.get("enabled", True)),
                    expected_fps=float(item.get("expected_fps", self.settings.max_capture_fps)),
                    width=width,
                    height=height,
                    reconnect_delay_seconds=float(item.get("reconnect_delay_seconds", self.settings.reconnect_delay_seconds)),
                    frame_skip=int(item.get("frame_skip", self.settings.frame_skip)),
                    buffer_size=int(item.get("buffer_size", self.settings.frame_queue_size)),
                    connect_timeout_seconds=float(item.get("connect_timeout_seconds", self.settings.camera_timeout_seconds)),
                    color_format=str(item.get("color_format", "bgr")),
                )
            )
        return cameras

    @staticmethod
    def _resolve_resolution(item: dict) -> tuple[int | None, int | None]:
        if "resolution" in item and isinstance(item["resolution"], str) and "x" in item["resolution"]:
            width, height = item["resolution"].split("x", maxsplit=1)
            return int(width), int(height)

        width = item.get("width")
        height = item.get("height")
        if width is None or height is None:
            return None, None
        return int(width), int(height)

    @staticmethod
    def _parse_source(source: object) -> str | int:
        if isinstance(source, int):
            return source
        if isinstance(source, str):
            raw = source.strip()
            if raw.isdigit():
                return int(raw)
            return raw
        return str(source)
