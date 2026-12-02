"""AI worker schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.ai_worker import AIWorkerStatus
from app.schemas.common import ORMBaseModel, PaginatedResponse, TimestampResponse, UUIDResponse


class AIWorkerBase(ORMBaseModel):
    worker_name: str = Field(min_length=1, max_length=120)
    worker_type: str = Field(min_length=1, max_length=80)
    version: str = Field(min_length=1, max_length=40)
    host: str = Field(min_length=1, max_length=255)
    status: AIWorkerStatus = AIWorkerStatus.UNKNOWN
    last_heartbeat: datetime | None = None
    gpu_name: str | None = Field(default=None, max_length=255)
    gpu_memory: int | None = Field(default=None, ge=0)
    fps: float | None = Field(default=None, ge=0)


class AIWorkerCreate(AIWorkerBase):
    pass


class AIWorkerUpdate(ORMBaseModel):
    worker_type: str | None = Field(default=None, max_length=80)
    version: str | None = Field(default=None, max_length=40)
    host: str | None = Field(default=None, max_length=255)
    status: AIWorkerStatus | None = None
    last_heartbeat: datetime | None = None
    gpu_name: str | None = Field(default=None, max_length=255)
    gpu_memory: int | None = Field(default=None, ge=0)
    fps: float | None = Field(default=None, ge=0)


class AIWorkerHeartbeatRequest(AIWorkerCreate):
    pass


class AIWorkerResponse(UUIDResponse, TimestampResponse, AIWorkerBase):
    pass


class AIWorkerListResponse(PaginatedResponse[AIWorkerResponse]):
    pass
