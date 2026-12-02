"""Alert service."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import asc, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import Settings
from app.core.exceptions import NotFoundError
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.camera import Camera
from app.models.event import Event
from app.repositories.alert import AlertRepository
from app.schemas.alert import AlertRead
from app.schemas.common import PaginationMeta
from app.services.base import CRUDService


class AlertService(CRUDService):
    def __init__(self, settings: Settings, repository: AlertRepository | None = None) -> None:
        super().__init__(repository or AlertRepository())
        self.settings = settings

    @staticmethod
    def _payload_dict(payload: str | None) -> dict[str, Any]:
        if not payload:
            return {}
        try:
            data = json.loads(payload)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}

    @staticmethod
    def _safe_media_path(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip().replace("\\", "/")
        if not text:
            return None
        while text.startswith("/"):
            text = text[1:]
        if ".." in Path(text).parts:
            return None
        return text

    def _media_url(self, path: str | None) -> str | None:
        safe = self._safe_media_path(path)
        if safe is None:
            return None
        return f"{self.settings.api_v1_prefix}/evidence/media/{safe}"

    def _serialize(self, alert: Alert, event: Event | None, camera: Camera | None) -> AlertRead:
        payload = self._payload_dict(event.payload if event is not None else None)
        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}

        snapshot_path = self._safe_media_path(payload.get("snapshot_path") or payload.get("snapshot"))
        video_path = self._safe_media_path(payload.get("video_clip_path") or payload.get("video_path") or payload.get("video_clip"))

        snapshot_id = Path(snapshot_path).stem if snapshot_path else None
        video_id = Path(video_path).stem if video_path else None
        confidence = payload.get("confidence", event.confidence if event is not None else None)
        try:
            confidence_value = float(confidence) if confidence is not None else None
        except (TypeError, ValueError):
            confidence_value = None

        return AlertRead(
            id=alert.id,
            camera_id=alert.camera_id,
            event_id=alert.event_id,
            title=alert.title,
            description=alert.description,
            severity=alert.severity,
            status=alert.status,
            created_at=alert.created_at,
            updated_at=alert.updated_at,
            is_deleted=alert.is_deleted,
            deleted_at=alert.deleted_at,
            camera_name=camera.name if camera is not None else None,
            event_type=(payload.get("event_type") or (event.event_type.value if event is not None else None)),
            confidence=confidence_value,
            timestamp=alert.created_at,
            snapshot_id=snapshot_id,
            video_id=video_id,
            snapshot_url=self._media_url(snapshot_path),
            video_url=self._media_url(video_path),
            message=(payload.get("message") if isinstance(payload.get("message"), str) else alert.description),
            acknowledged=alert.status in {AlertStatus.ACKNOWLEDGED, AlertStatus.RESOLVED},
            resolved=alert.status == AlertStatus.RESOLVED,
            detection_label=(metadata.get("class_name") if isinstance(metadata.get("class_name"), str) else None),
        )

    async def list_alerts(
        self,
        session: AsyncSession,
        *,
        page: int = 1,
        size: int = 20,
        search: str | None = None,
        camera_id: UUID | None = None,
        severity: AlertSeverity | None = None,
        status: AlertStatus | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[AlertRead], PaginationMeta]:
        statement = select(Alert, Event, Camera).join(Event, Alert.event_id == Event.id, isouter=True).join(Camera, Alert.camera_id == Camera.id, isouter=True).where(Alert.is_deleted.is_(False))
        if camera_id is not None:
            statement = statement.where(Alert.camera_id == camera_id)
        if severity is not None:
            statement = statement.where(Alert.severity == severity)
        if status is not None:
            statement = statement.where(Alert.status == status)

        sort_map = {
            "created_at": Alert.created_at,
            "updated_at": Alert.updated_at,
            "severity": Alert.severity,
            "status": Alert.status,
            "title": Alert.title,
        }
        sort_column = sort_map.get(sort_by, Alert.created_at)
        statement = statement.order_by(asc(sort_column) if sort_order.lower() == "asc" else desc(sort_column))

        rows = (await session.execute(statement)).all()
        items = [self._serialize(alert, event, camera) for alert, event, camera in rows]

        if search:
            term = search.strip().lower()
            items = [
                item
                for item in items
                if term in " ".join(
                    [
                        (item.title or "").lower(),
                        (item.camera_name or "").lower(),
                        (item.event_type or "").lower(),
                        (item.message or "").lower(),
                    ]
                )
            ]

        total = len(items)
        start = (page - 1) * size
        end = start + size
        paged_items = items[start:end]
        total_pages = max((total + size - 1) // size, 1) if total else 1
        return paged_items, PaginationMeta(page=page, size=size, total=total, total_pages=total_pages)

    async def get_alert_read(self, session: AsyncSession, alert_id: UUID) -> AlertRead:
        statement = select(Alert, Event, Camera).join(Event, Alert.event_id == Event.id, isouter=True).join(Camera, Alert.camera_id == Camera.id, isouter=True).where(Alert.id == alert_id, Alert.is_deleted.is_(False))
        row = (await session.execute(statement)).first()
        if row is None:
            raise NotFoundError("Alert not found")
        alert, event, camera = row
        return self._serialize(alert, event, camera)

    async def acknowledge(self, session: AsyncSession, alert_id: UUID) -> AlertRead:
        alert = await self.repository.get(session, alert_id)
        if alert is None:
            raise NotFoundError("Alert not found")
        alert.status = AlertStatus.ACKNOWLEDGED
        await session.commit()
        return await self.get_alert_read(session, alert_id)

    async def resolve(self, session: AsyncSession, alert_id: UUID) -> AlertRead:
        alert = await self.repository.get(session, alert_id)
        if alert is None:
            raise NotFoundError("Alert not found")
        alert.status = AlertStatus.RESOLVED
        await session.commit()
        return await self.get_alert_read(session, alert_id)

    async def dismiss(self, session: AsyncSession, alert_id: UUID) -> AlertRead:
        alert = await self.repository.get(session, alert_id)
        if alert is None:
            raise NotFoundError("Alert not found")
        alert.status = AlertStatus.DISMISSED
        await session.commit()
        return await self.get_alert_read(session, alert_id)

    async def delete_alert(self, session: AsyncSession, alert_id: UUID) -> None:
        alert = await self.repository.get(session, alert_id)
        if alert is None:
            raise NotFoundError("Alert not found")
        alert.soft_delete()
        await session.commit()