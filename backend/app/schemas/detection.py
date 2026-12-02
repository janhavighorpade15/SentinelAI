"""AI detection schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, ConfigDict, field_validator

from app.schemas.common import ORMBaseModel, PaginatedResponse, TimestampResponse, UUIDResponse


class BoundingBox(ORMBaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class DetectionBase(ORMBaseModel):
    camera_id: UUID | None = None
    track_id: int = Field(ge=0)
    object_type: str = Field(min_length=1, max_length=120)
    confidence: float = Field(ge=0.0, le=1.0)
    bounding_box: BoundingBox
    zone_id: UUID | None = None
    frame_timestamp: datetime = Field(validation_alias=AliasChoices("timestamp", "frame_timestamp"))
    snapshot_path: str | None = Field(default=None, max_length=1024, validation_alias=AliasChoices("snapshot", "snapshot_path"))
    video_clip_path: str | None = Field(default=None, max_length=1024, validation_alias=AliasChoices("video_clip", "video_clip_path"))
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("object_type")
    @classmethod
    def normalize_object_type(cls, value: str) -> str:
        return value.strip().lower()


class DetectionCreate(DetectionBase):
    camera_id: UUID


class DetectionUpdate(ORMBaseModel):
    track_id: int | None = Field(default=None, ge=0)
    object_type: str | None = Field(default=None, min_length=1, max_length=120)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    bounding_box: BoundingBox | None = None
    zone_id: UUID | None = None
    frame_timestamp: datetime | None = Field(default=None, validation_alias=AliasChoices("timestamp", "frame_timestamp"))
    snapshot_path: str | None = Field(default=None, max_length=1024, validation_alias=AliasChoices("snapshot", "snapshot_path"))
    video_clip_path: str | None = Field(default=None, max_length=1024, validation_alias=AliasChoices("video_clip", "video_clip_path"))
    metadata: dict[str, Any] | None = None


class DetectionResponse(UUIDResponse, TimestampResponse, DetectionBase):
    metadata: dict[str, Any] = Field(default_factory=dict, alias="payload_metadata")


class DetectionListResponse(PaginatedResponse[DetectionResponse]):
    pass


class DetectionBatchRequest(ORMBaseModel):
    detections: list[DetectionCreate]


class DetectionIngestResponse(ORMBaseModel):
    detection: DetectionResponse
    event_id: UUID
    alert_ids: list[UUID] = Field(default_factory=list)


class DetectionMediaUpdateRequest(ORMBaseModel):
    detection_id: UUID
    snapshot_path: str | None = Field(default=None, max_length=1024)
    video_clip_path: str | None = Field(default=None, max_length=1024)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DetectionMediaResponse(ORMBaseModel):
    detection: DetectionResponse
