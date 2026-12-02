"""Health check schemas."""

from __future__ import annotations

from pydantic import Field

from app.schemas.common import ORMBaseModel


class ServiceHealth(ORMBaseModel):
    status: str
    detail: str | None = None


class HealthCheckResponse(ORMBaseModel):
    status: str = Field(default="ok")
    app_name: str
    version: str
    environment: str
    database: ServiceHealth
    redis: ServiceHealth