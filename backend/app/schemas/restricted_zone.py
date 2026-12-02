"""Restricted zone schemas."""

from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.schemas.common import ORMBaseModel, PaginatedResponse, SoftDeleteResponse, TimestampResponse, UUIDResponse


class RestrictedZoneBase(ORMBaseModel):
    camera_id: UUID
    name: str = Field(max_length=255)
    polygon: str = Field(max_length=4000)
    is_active: bool = True


class RestrictedZoneCreate(RestrictedZoneBase):
    pass


class RestrictedZoneUpdate(ORMBaseModel):
    name: str | None = Field(default=None, max_length=255)
    polygon: str | None = Field(default=None, max_length=4000)
    is_active: bool | None = None


class RestrictedZoneRead(UUIDResponse, TimestampResponse, SoftDeleteResponse, RestrictedZoneBase):
    pass


class RestrictedZoneList(PaginatedResponse[RestrictedZoneRead]):
    pass