"""AI ingestion orchestration service."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Mapping
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import Settings
from app.core.exceptions import NotFoundError
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.ai_worker import AIWorkerStatus
from app.models.camera import Camera
from app.models.event import Event, EventType
from app.models.system_log import SystemLog
from app.repositories.alert import AlertRepository
from app.repositories.camera import CameraRepository
from app.repositories.event import EventRepository
from app.repositories.system_log import SystemLogRepository
from app.schemas.ai import AIBatchSummaryResponse, AIServiceStatusResponse, AIStatisticsResponse
from app.schemas.ai_worker import AIWorkerHeartbeatRequest, AIWorkerResponse
from app.schemas.detection import DetectionBatchRequest, DetectionCreate, DetectionIngestResponse, DetectionMediaResponse, DetectionMediaUpdateRequest, DetectionResponse
from app.services.ai_rules import AlertDecision, AlertRuleEngine, DetectionContext, DetectionEventTypeResolver, build_default_alert_rule_engine
from app.services.detection import DetectionService
from app.services.ai_worker import AIWorkerService
from app.websocket.manager import WebSocketManager
from app.database.session import AsyncSessionLocal


class AIIntegrationService:
    def __init__(
        self,
        *,
        settings: Settings,
        websocket_manager: WebSocketManager | None = None,
        detection_service: DetectionService | None = None,
        worker_service: AIWorkerService | None = None,
        event_repository: EventRepository | None = None,
        alert_repository: AlertRepository | None = None,
        camera_repository: CameraRepository | None = None,
        system_log_repository: SystemLogRepository | None = None,
        rule_engine: AlertRuleEngine | None = None,
        event_resolver: DetectionEventTypeResolver | None = None,
    ) -> None:
        self.settings = settings
        self.websocket_manager = websocket_manager
        self.detection_service = detection_service or DetectionService()
        self.worker_service = worker_service or AIWorkerService(settings=settings, websocket_manager=websocket_manager)
        self.event_repository = event_repository or EventRepository()
        self.alert_repository = alert_repository or AlertRepository()
        self.camera_repository = camera_repository or CameraRepository()
        self.system_log_repository = system_log_repository or SystemLogRepository()
        self.rule_engine = rule_engine or build_default_alert_rule_engine()
        self.event_resolver = event_resolver or DetectionEventTypeResolver()

    async def ingest_detection(self, session: AsyncSession, payload: DetectionCreate) -> DetectionIngestResponse:
        camera = await self._get_camera(session, payload.camera_id)
        zone = None
        if payload.zone_id is not None:
            zone = await self._get_zone(session, payload.zone_id)

        detection = await self.detection_service.create_detection(session, payload)
        event_type = self.event_resolver.resolve(detection, camera=camera)
        event = await self.event_repository.create(
            session,
            {
                "camera_id": detection.camera_id,
                "event_type": event_type,
                "source": "ai-engine",
                "severity": self._base_event_severity(event_type),
                "confidence": detection.confidence,
                "payload": json.dumps(self._serialize_detection(detection), default=str),
            },
        )

        decisions = await self.rule_engine.evaluate(
            DetectionContext(
                detection=detection,
                camera=camera,
                worker=None,
                zone=zone,
                current_time=detection.frame_timestamp,
            )
        )

        alerts = await self._create_alerts(session, detection, event, decisions)
        await self._audit(session, "Detection Received", "Detection stored and pipeline executed", self._serialize_detection(detection))
        await session.commit()

        if self.websocket_manager is not None:
            await self.websocket_manager.broadcast("new_detection", {"detection": DetectionResponse.model_validate(detection, from_attributes=True).model_dump(mode="json")})
            for alert in alerts:
                await self.websocket_manager.broadcast("new_alert", {"alert": {"id": str(alert.id), "title": alert.title, "severity": alert.severity.value, "status": alert.status.value}})
            await self.websocket_manager.broadcast("camera_status", {"camera_id": str(camera.id), "status": camera.status.value, "health_status": camera.health_status.value})

        return DetectionIngestResponse(
            detection=DetectionResponse.model_validate(detection, from_attributes=True),
            event_id=event.id,
            alert_ids=[alert.id for alert in alerts],
        )

    async def ingest_batch(self, payload: DetectionBatchRequest) -> AIBatchSummaryResponse:
        start = time.perf_counter()
        accepted = 0
        rejected = 0
        semaphore = asyncio.Semaphore(20)

        async def process_one(detection_payload: DetectionCreate) -> None:
            nonlocal accepted, rejected
            async with semaphore:
                try:
                    async with AsyncSessionLocal() as session:
                        await self.ingest_detection(session, detection_payload)
                    accepted += 1
                except Exception:
                    rejected += 1

        await asyncio.gather(*(process_one(detection_payload) for detection_payload in payload.detections))
        processing_time = time.perf_counter() - start
        return AIBatchSummaryResponse(accepted=accepted, rejected=rejected, processing_time=processing_time)

    async def heartbeat(self, session: AsyncSession, payload: AIWorkerHeartbeatRequest) -> AIWorkerResponse:
        worker = await self.worker_service.heartbeat(session, payload)
        await self._audit(session, "Heartbeat", f"Heartbeat received from {payload.worker_name}", payload.model_dump(mode="json"))
        return worker

    async def record_snapshot(self, session: AsyncSession, payload: DetectionMediaUpdateRequest) -> DetectionMediaResponse:
        detection = await self.detection_service.record_media_metadata(session, payload)
        await self._audit(session, "Snapshot Stored", f"Snapshot metadata saved for detection {detection.id}", payload.model_dump(mode="json"))
        await session.commit()
        return DetectionMediaResponse(detection=DetectionResponse.model_validate(detection, from_attributes=True))

    async def record_video(self, session: AsyncSession, payload: DetectionMediaUpdateRequest) -> DetectionMediaResponse:
        detection = await self.detection_service.record_media_metadata(session, payload)
        await self._audit(session, "Video Stored", f"Video metadata saved for detection {detection.id}", payload.model_dump(mode="json"))
        await session.commit()
        return DetectionMediaResponse(detection=DetectionResponse.model_validate(detection, from_attributes=True))

    async def status(self, session: AsyncSession) -> AIServiceStatusResponse:
        worker_status = await self.worker_service.get_status_summary(session)
        active_cameras = int((await session.execute(select(func.count()).select_from(Camera).where(Camera.is_deleted.is_(False)))).scalar_one())
        return AIServiceStatusResponse(
            status=worker_status.status,
            online_workers=worker_status.online_workers,
            offline_workers=worker_status.offline_workers,
            active_cameras=active_cameras,
            last_heartbeat=worker_status.last_heartbeat,
        )

    async def workers(self, session: AsyncSession, *, page: int = 1, size: int = 20) -> tuple[list[AIWorkerResponse], int]:
        items, meta = await self.worker_service.list_workers(session, page=page, size=size)
        return [AIWorkerResponse.model_validate(worker, from_attributes=True) for worker in items], meta

    async def statistics(self, session: AsyncSession) -> AIStatisticsResponse:
        today_detections = await self.detection_service.count_today(session)
        today_alerts = await self._count_alerts_today(session)
        online_workers = await self._count_workers_by_status(session, AIWorkerStatus.ONLINE)
        offline_workers = await self._count_workers_by_status(session, AIWorkerStatus.OFFLINE)
        camera_count = int((await session.execute(select(func.count()).select_from(Camera).where(Camera.is_deleted.is_(False)))).scalar_one())
        fps = await self._sum_worker_fps(session)
        return AIStatisticsResponse(
            detections_today=today_detections,
            alerts_today=today_alerts,
            fps=fps,
            online_workers=online_workers,
            offline_workers=offline_workers,
            camera_count=camera_count,
        )

    async def _create_alerts(self, session: AsyncSession, detection, event, decisions: list[AlertDecision]):
        created_alerts = []
        for decision in decisions:
            alert = await self.alert_repository.create(
                session,
                {
                    "camera_id": detection.camera_id,
                    "event_id": event.id,
                    "title": decision.title,
                    "description": decision.description,
                    "severity": decision.severity,
                    "status": AlertStatus.OPEN,
                },
            )
            created_alerts.append(alert)
            await self._audit(session, "Alert Created", decision.title, {"detection_id": str(detection.id), "alert_id": str(alert.id)})
        return created_alerts

    async def _get_camera(self, session: AsyncSession, camera_id: UUID | None) -> Camera:
        if camera_id is None:
            raise NotFoundError("camera_id is required")
        camera = await self.camera_repository.get(session, camera_id)
        if camera is None:
            raise NotFoundError("Camera not found")
        return camera

    async def _get_zone(self, session: AsyncSession, zone_id: UUID):
        from app.repositories.restricted_zone import RestrictedZoneRepository

        repository = RestrictedZoneRepository()
        zone = await repository.get(session, zone_id)
        if zone is None:
            raise NotFoundError("Restricted zone not found")
        return zone

    async def _audit(self, session: AsyncSession, category: str, message: str, payload: Mapping[str, object] | None = None) -> None:
        await self.system_log_repository.create(
            session,
            {
                "level": "info",
                "category": category,
                "message": message,
                "payload": json.dumps(payload or {}, default=str),
            },
        )

    @staticmethod
    def _serialize_detection(detection) -> dict[str, object]:
        return {
            "id": str(detection.id),
            "camera_id": str(detection.camera_id) if detection.camera_id else None,
            "track_id": detection.track_id,
            "object_type": detection.object_type,
            "confidence": detection.confidence,
            "bounding_box": detection.bounding_box,
            "zone_id": str(detection.zone_id) if detection.zone_id else None,
            "frame_timestamp": detection.frame_timestamp.isoformat(),
            "received_at": detection.received_at.isoformat(),
            "snapshot_path": detection.snapshot_path,
            "video_clip_path": detection.video_clip_path,
            "metadata": detection.payload_metadata,
        }

    @staticmethod
    def _base_event_severity(event_type: EventType) -> str:
        if event_type in {EventType.RESTRICTED_ZONE, EventType.CAMERA_OFFLINE, EventType.FIRE, EventType.SMOKE}:
            return "high"
        if event_type in {EventType.PERSON_DETECTED, EventType.MOTION_DETECTED, EventType.VEHICLE}:
            return "medium"
        return "info"

    async def _count_alerts_today(self, session: AsyncSession) -> int:
        start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        statement = select(func.count()).select_from(Alert).where(Alert.created_at >= start_of_day)
        return int((await session.execute(statement)).scalar_one())

    async def _count_workers_by_status(self, session: AsyncSession, status: AIWorkerStatus) -> int:
        statement = select(func.count()).select_from(self.worker_service.repository.model).where(self.worker_service.repository.model.status == status)
        return int((await session.execute(statement)).scalar_one())

    async def _sum_worker_fps(self, session: AsyncSession) -> float:
        statement = select(func.coalesce(func.sum(self.worker_service.repository.model.fps), 0.0)).select_from(self.worker_service.repository.model).where(self.worker_service.repository.model.status == AIWorkerStatus.ONLINE)
        return float((await session.execute(statement)).scalar_one())