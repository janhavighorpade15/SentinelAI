from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import Settings
from app.core.exceptions import NotFoundError
from app.models.camera import Camera
from app.models.event import Event
from app.schemas.common import PaginationMeta
from app.schemas.evidence import EvidenceRead


class EvidenceService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._project_root = settings.project_root
        self._ai_storage_root = self._project_root / "ai_engine" / "storage"
        self._logs_root = self._project_root / "logs" / "ai"

    def _safe_relative(self, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip().replace('\\', '/')
        if not text:
            return None
        while text.startswith('/'):
            text = text[1:]
        if '..' in Path(text).parts:
            return None
        return text

    def _media_url(self, path: str | None) -> str | None:
        rel = self._safe_relative(path)
        if rel is None:
            return None
        return f"{self.settings.api_v1_prefix}/evidence/media/{rel}"

    def _parse_payload(self, payload: str) -> dict[str, Any]:
        try:
            data = json.loads(payload)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}

    def _build_item(self, event: Event, camera_name: str) -> EvidenceRead | None:
        payload = self._parse_payload(event.payload)
        snapshot_path = payload.get('snapshot_path') or payload.get('snapshot')
        video_path = payload.get('video_clip_path') or payload.get('video_path') or payload.get('video_clip')

        if not snapshot_path and not video_path:
            return None

        metadata = payload.get('metadata') if isinstance(payload.get('metadata'), dict) else {}
        event_type = str(payload.get('event_type') or event.event_type.value)
        label = metadata.get('class_name') if isinstance(metadata.get('class_name'), str) else None
        message = str(payload.get('message')) if payload.get('message') else None

        confidence_raw = payload.get('confidence', event.confidence)
        try:
            confidence = float(confidence_raw) if confidence_raw is not None else 0.0
        except (TypeError, ValueError):
            confidence = 0.0

        return EvidenceRead(
            id=event.id,
            event_id=event.id,
            camera_id=event.camera_id,
            camera_name=camera_name,
            event_type=event_type,
            confidence=confidence,
            severity=event.severity,
            timestamp=event.created_at,
            detection_label=label,
            message=message,
            snapshot_path=self._safe_relative(snapshot_path),
            video_clip_path=self._safe_relative(video_path),
            snapshot_url=self._media_url(snapshot_path),
            video_url=self._media_url(video_path),
            metadata=metadata,
        )

    async def list_evidence(
        self,
        session: AsyncSession,
        *,
        page: int = 1,
        size: int = 20,
        search: str | None = None,
        camera_id: UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[list[EvidenceRead], PaginationMeta]:
        statement = select(Event, Camera.name).join(Camera, Event.camera_id == Camera.id, isouter=True).where(Event.is_deleted.is_(False))
        if camera_id is not None:
            statement = statement.where(Event.camera_id == camera_id)
        if date_from is not None:
            statement = statement.where(Event.created_at >= date_from)
        if date_to is not None:
            statement = statement.where(Event.created_at <= date_to)

        rows = (await session.execute(statement.order_by(Event.created_at.desc()))).all()
        items: list[EvidenceRead] = []
        term = search.strip().lower() if search else None

        for event, camera_name in rows:
            item = self._build_item(event, camera_name or 'Unknown Camera')
            if item is None:
                continue
            if term:
                haystack = ' '.join(
                    [
                        item.camera_name.lower(),
                        item.event_type.lower(),
                        (item.detection_label or '').lower(),
                        (item.message or '').lower(),
                    ]
                )
                if term not in haystack:
                    continue
            items.append(item)

        total = len(items)
        start = (page - 1) * size
        end = start + size
        paged = items[start:end]
        total_pages = max((total + size - 1) // size, 1) if total else 1
        return paged, PaginationMeta(page=page, size=size, total=total, total_pages=total_pages)

    async def delete_evidence(self, session: AsyncSession, event_id: UUID) -> None:
        event = await session.get(Event, event_id)
        if event is None or event.is_deleted:
            raise NotFoundError('Evidence event not found')
        event.soft_delete()
        await session.commit()

    def resolve_media_path(self, relative_path: str) -> Path | None:
        normalized = self._safe_relative(relative_path)
        if normalized is None:
            return None

        candidate_paths = [
            (self._ai_storage_root / normalized),
            (self._logs_root / normalized.replace('evidence/', '')),
        ]
        for candidate in candidate_paths:
            try:
                resolved = candidate.resolve()
            except OSError:
                continue
            if not resolved.exists() or not resolved.is_file():
                continue
            if resolved.is_relative_to(self._project_root):
                return resolved
        return None
