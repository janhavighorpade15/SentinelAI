"""Detection service for AI ingestion and media metadata."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.detection import Detection
from app.repositories.detection import DetectionRepository
from app.schemas.detection import DetectionCreate, DetectionMediaUpdateRequest
from app.schemas.common import PaginationMeta
from app.services.base import CRUDService


class DetectionService(CRUDService):
    def __init__(self, repository: DetectionRepository | None = None) -> None:
        super().__init__(repository or DetectionRepository())
        self.detection_repository = self.repository

    async def create_detection(self, session: AsyncSession, payload: DetectionCreate | Mapping[str, Any]) -> Detection:
        data = self._normalize_payload(payload)
        return await self.detection_repository.create(session, data)

    async def list_detections(self, session: AsyncSession, *, camera_id: UUID | None = None, zone_id: UUID | None = None, object_type: str | None = None, page: int = 1, size: int = 20, order_by: str = "-received_at") -> tuple[list[Detection], PaginationMeta]:
        items, total = await self.detection_repository.list(session, camera_id=camera_id, zone_id=zone_id, object_type=object_type, page=page, size=size, order_by=order_by)
        total_pages = max((total + size - 1) // size, 1) if total else 1
        return items, PaginationMeta(page=page, size=size, total=total, total_pages=total_pages)

    async def get_detection(self, session: AsyncSession, detection_id: UUID) -> Detection:
        detection = await self.detection_repository.get(session, detection_id)
        if detection is None:
            raise NotFoundError("Detection not found")
        return detection

    async def record_media_metadata(self, session: AsyncSession, payload: DetectionMediaUpdateRequest) -> Detection:
        detection = await self.get_detection(session, payload.detection_id)
        if payload.snapshot_path is not None:
            detection.snapshot_path = payload.snapshot_path
        if payload.video_clip_path is not None:
            detection.video_clip_path = payload.video_clip_path
        if payload.metadata:
            merged_metadata = dict(detection.payload_metadata)
            merged_metadata.update(payload.metadata)
            detection.payload_metadata = merged_metadata
        await session.flush()
        await session.refresh(detection)
        return detection

    async def count_today(self, session: AsyncSession) -> int:
        return await self.detection_repository.count_today(session)

    @staticmethod
    def _normalize_payload(payload: DetectionCreate | Mapping[str, Any]) -> dict[str, Any]:
        if isinstance(payload, DetectionCreate):
            data = payload.model_dump(mode="python", exclude_none=False)
        else:
            data = dict(payload)
        bounding_box = data.get("bounding_box")
        if hasattr(bounding_box, "model_dump"):
            data["bounding_box"] = bounding_box.model_dump()
        elif isinstance(bounding_box, dict):
            data["bounding_box"] = bounding_box
        metadata = data.get("metadata") or {}
        data["payload_metadata"] = metadata
        data.pop("metadata", None)
        return data