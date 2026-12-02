"""Notification schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.models.notification import NotificationStatus
from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse


class NotificationBase(ORMBaseModel):
    user_id: UUID
    alert_id: UUID | None = None
    title: str = Field(max_length=255)
    message: str
    channel: str = Field(default="in_app", max_length=64)
    status: NotificationStatus = NotificationStatus.PENDING
    sent_at: str | None = None


class NotificationCreate(NotificationBase):
    pass


class NotificationUpdate(ORMBaseModel):
    title: str | None = Field(default=None, max_length=255)
    message: str | None = None
    channel: str | None = Field(default=None, max_length=64)
    status: NotificationStatus | None = None
    sent_at: str | None = None


class NotificationRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, NotificationBase):
    pass


class NotificationList(PaginatedResponse[NotificationRead]):
    pass