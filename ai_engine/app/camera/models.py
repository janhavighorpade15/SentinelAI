from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class CameraWorkerState(StrEnum):
    STARTING = "starting"
    RUNNING = "running"
    RECONNECTING = "reconnecting"
    STOPPED = "stopped"
    FAILED = "failed"


@dataclass(slots=True)
class CameraStreamConfig:
    camera_id: str
    source: str | int
    camera_name: str | None = None
    enabled: bool = True
    expected_fps: float = 10.0
    width: int | None = None
    height: int | None = None
    reconnect_delay_seconds: float = 5.0
    frame_skip: int = 0
    buffer_size: int = 64
    connect_timeout_seconds: float = 10.0
    color_format: str = "bgr"


@dataclass(slots=True)
class CameraStats:
    camera_id: str
    status: CameraWorkerState = CameraWorkerState.STOPPED
    current_fps: float = 0.0
    frames_received: int = 0
    dropped_frames: int = 0
    avg_capture_time_ms: float = 0.0
    reconnect_count: int = 0
    last_frame_at: datetime | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_error: str | None = None

    @property
    def uptime_seconds(self) -> float:
        return max(0.0, (datetime.now(UTC) - self.started_at).total_seconds())


@dataclass(slots=True)
class ProcessedFramePacket:
    camera_id: str
    frame_id: int
    frame: Any
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
