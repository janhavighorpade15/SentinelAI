from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMBaseModel


class StreamFrameIngestRequest(ORMBaseModel):
    frame_base64: str = Field(min_length=1)
    timestamp: datetime
    fps: float = 0.0
    capture_fps: float = 0.0
    inference_fps: float = 0.0
    tracking_fps: float = 0.0
    display_fps: float = 0.0
    avg_inference_time_ms: float = 0.0
    avg_capture_time_ms: float = 0.0
    health_status: str = "healthy"
    status: str = "online"
    resolution: str | None = None
    backend_status: str = "online"
    metadata: dict[str, Any] = Field(default_factory=dict)
