"""Alert schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.alert import AlertSeverity, AlertStatus
from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse


class AlertBase(ORMBaseModel):
    camera_id: UUID | None = None
    event_id: UUID | None = None
    title: str = Field(max_length=255)
    description: str | None = None
    severity: AlertSeverity = AlertSeverity.MEDIUM
    status: AlertStatus = AlertStatus.OPEN


class AlertCreate(AlertBase):
    pass


class AlertUpdate(ORMBaseModel):
    title: str | None = Field(default=None, max_length=255)
    description: str | None = None
    severity: AlertSeverity | None = None
    status: AlertStatus | None = None


class AlertRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, AlertBase):
    camera_name: str | None = None
    event_type: str | None = None
    confidence: float | None = None
    timestamp: datetime
    snapshot_id: str | None = None
    video_id: str | None = None
    snapshot_url: str | None = None
    video_url: str | None = None
    message: str | None = None
    acknowledged: bool = False
    resolved: bool = False
    detection_label: str | None = None


class AlertList(PaginatedResponse[AlertRead]):
    pass