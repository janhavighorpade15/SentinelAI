from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import ORMBaseModel, PaginatedResponse


class EvidenceRead(ORMBaseModel):
    id: UUID
    event_id: UUID
    camera_id: UUID | None = None
    camera_name: str
    event_type: str
    confidence: float = 0.0
    severity: str = "info"
    timestamp: datetime
    detection_label: str | None = None
    message: str | None = None
    snapshot_path: str | None = None
    video_clip_path: str | None = None
    snapshot_url: str | None = None
    video_url: str | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class EvidenceList(PaginatedResponse[EvidenceRead]):
    pass
