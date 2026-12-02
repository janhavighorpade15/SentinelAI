"""Shared AI integration schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.common import ORMBaseModel


class AIServiceStatusResponse(ORMBaseModel):
    status: str = Field(default="ok")
    online_workers: int = 0
    offline_workers: int = 0
    active_cameras: int = 0
    last_heartbeat: datetime | None = None


class AIStatisticsResponse(ORMBaseModel):
    detections_today: int
    alerts_today: int
    fps: float
    online_workers: int
    offline_workers: int
    camera_count: int


class AIBatchSummaryResponse(ORMBaseModel):
    accepted: int
    rejected: int
    processing_time: float
