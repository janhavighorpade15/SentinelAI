"""Event schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.models.event import EventType
from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse


class EventBase(ORMBaseModel):
    camera_id: UUID | None = None
    event_type: EventType = EventType.UNKNOWN
    source: str = Field(default="ai-engine", max_length=120)
    severity: str = Field(default="medium", max_length=32)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    payload: str


class EventCreate(EventBase):
    pass


class EventUpdate(ORMBaseModel):
    event_type: EventType | None = None
    source: str | None = Field(default=None, max_length=120)
    severity: str | None = Field(default=None, max_length=32)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    payload: str | None = None


class EventRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, EventBase):
    pass


class EventList(PaginatedResponse[EventRead]):
    pass