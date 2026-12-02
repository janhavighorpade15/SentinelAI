"""Camera schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_serializer

from app.models.camera import CameraHealthStatus, CameraStatus, CameraStreamType
from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse
from app.utils.rtsp import mask_rtsp_url


class CameraBase(ORMBaseModel):
    camera_code: str = Field(max_length=64)
    name: str = Field(max_length=255)
    location: str | None = Field(default=None, max_length=255)
    building: str | None = Field(default=None, max_length=255)
    floor: str | None = Field(default=None, max_length=64)
    department: str | None = Field(default=None, max_length=255)
    manufacturer: str | None = Field(default=None, max_length=255)
    model: str | None = Field(default=None, max_length=255)
    ip_address: str = Field(max_length=45)
    rtsp_url: str = Field(max_length=512)
    http_url: str | None = Field(default=None, max_length=512)
    username: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, max_length=255)
    port: int = Field(default=554, ge=1, le=65535)
    resolution: str | None = Field(default=None, max_length=32)
    fps: int | None = Field(default=None, ge=1, le=240)
    codec: str | None = Field(default=None, max_length=32)
    timezone: str | None = Field(default=None, max_length=64)
    status: CameraStatus = CameraStatus.UNKNOWN
    health_status: CameraHealthStatus = CameraHealthStatus.UNKNOWN
    last_seen: datetime | None = None
    is_active: bool = True
    is_recording: bool = False
    stream_type: CameraStreamType = CameraStreamType.RTSP
    group_name: str | None = Field(default=None, max_length=255)
    tags: list[str] = Field(default_factory=list)
    recording_enabled: bool = True
    ai_enabled: bool = True
    alert_enabled: bool = True
    snapshot_enabled: bool = True
    motion_detection_enabled: bool = True
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    health_score: int = Field(default=0, ge=0, le=100)
    description: str | None = Field(default=None, max_length=255)


class CameraCreate(CameraBase):
    pass


class CameraUpdate(ORMBaseModel):
    camera_code: str | None = Field(default=None, max_length=64)
    name: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    building: str | None = Field(default=None, max_length=255)
    floor: str | None = Field(default=None, max_length=64)
    department: str | None = Field(default=None, max_length=255)
    manufacturer: str | None = Field(default=None, max_length=255)
    model: str | None = Field(default=None, max_length=255)
    ip_address: str | None = Field(default=None, max_length=45)
    rtsp_url: str | None = Field(default=None, max_length=512)
    http_url: str | None = Field(default=None, max_length=512)
    username: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    resolution: str | None = Field(default=None, max_length=32)
    fps: int | None = Field(default=None, ge=1, le=240)
    codec: str | None = Field(default=None, max_length=32)
    timezone: str | None = Field(default=None, max_length=64)
    status: CameraStatus | None = None
    health_status: CameraHealthStatus | None = None
    last_seen: datetime | None = None
    is_active: bool | None = None
    is_recording: bool | None = None
    stream_type: CameraStreamType | None = None
    group_name: str | None = Field(default=None, max_length=255)
    tags: list[str] | None = None
    recording_enabled: bool | None = None
    ai_enabled: bool | None = None
    alert_enabled: bool | None = None
    snapshot_enabled: bool | None = None
    motion_detection_enabled: bool | None = None
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    health_score: int | None = Field(default=None, ge=0, le=100)
    description: str | None = Field(default=None, max_length=255)


class CameraResponse(UUIDResponse, TimestampResponse, SoftDeleteResponse, CameraBase):
    @field_serializer("rtsp_url")
    def serialize_rtsp_url(self, value: str, _info) -> str:
        return mask_rtsp_url(value)


class CameraListResponse(PaginatedResponse[CameraResponse]):
    pass


class CameraStatusResponse(ORMBaseModel):
    camera_id: UUID
    camera_code: str
    name: str
    status: CameraStatus
    last_seen: datetime | None = None
    health_score: int
    health_status: CameraHealthStatus
    is_active: bool
    is_recording: bool


class CameraHealthResponse(ORMBaseModel):
    camera_id: UUID
    connection_status: str
    last_heartbeat: datetime | None = None
    stream_status: str
    configuration_status: str
    health_percentage: int
    health_level: CameraHealthStatus


class CameraConnectionTestRequest(ORMBaseModel):
    rtsp_url: str
    username: str | None = None
    password: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)


class CameraConnectionTestResponse(ORMBaseModel):
    status: str
    detail: str | None = None


class CameraListQuery(ORMBaseModel):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
    search: str | None = None
    sort_by: str = Field(default="-created_at")
    group_name: str | None = None
    status: CameraStatus | None = None
    health_status: CameraHealthStatus | None = None
    is_active: bool | None = None
    is_recording: bool | None = None
    stream_type: CameraStreamType | None = None


CameraRead = CameraResponse
CameraList = CameraListResponse
CameraValidateRTSP = CameraConnectionTestRequest
CameraHealthRead = CameraHealthResponse