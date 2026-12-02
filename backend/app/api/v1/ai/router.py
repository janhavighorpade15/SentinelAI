"""AI integration endpoints and websocket fan-out."""

from __future__ import annotations

import json
from urllib.parse import urlparse
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select

from app.api.deps import get_ai_integration_service, get_ai_worker_service, require_ai_auth, get_settings_dependency
from app.models.alert import AlertSeverity, AlertStatus
from app.models.event import Event, EventType
from app.core.security import decode_token
from app.database.session import AsyncSessionLocal
from app.repositories.alert import AlertRepository
from app.repositories.camera import CameraRepository
from app.repositories.event import EventRepository
from app.schemas.ai import AIBatchSummaryResponse, AIServiceStatusResponse, AIStatisticsResponse
from app.schemas.ai_worker import AIWorkerHeartbeatRequest, AIWorkerListResponse, AIWorkerResponse
from app.schemas.detection import DetectionBatchRequest, DetectionCreate, DetectionIngestResponse, DetectionMediaResponse, DetectionMediaUpdateRequest

router = APIRouter()

ALLOWED_WEBSOCKET_CHANNELS = {"new_detection", "new_alert", "worker_online", "worker_offline", "camera_status"}


def _coerce_event_type(value: Any) -> EventType:
    raw = str(value or "").strip().lower()
    valid_values = {item.value: item for item in EventType}
    return valid_values.get(raw, EventType.UNKNOWN)


def _coerce_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _coerce_alert_severity(value: Any) -> AlertSeverity:
    raw = str(value or "").strip().lower()
    if raw == "critical":
        return AlertSeverity.CRITICAL
    if raw == "high":
        return AlertSeverity.HIGH
    if raw == "low":
        return AlertSeverity.LOW
    if raw == "info":
        return AlertSeverity.INFO
    return AlertSeverity.MEDIUM


def _alert_title(payload: dict[str, Any], event_type: EventType) -> str:
    direct = str(payload.get("message") or "").strip()
    if direct:
        return direct
    return event_type.value.replace("_", " ").title()


def _merge_event_payload(event: Event, payload: dict[str, Any]) -> None:
    data: dict[str, Any]
    try:
        parsed = json.loads(event.payload)
        data = parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        data = {}

    if payload.get("snapshot_path"):
        data["snapshot_path"] = payload["snapshot_path"]
    if payload.get("video_clip_path"):
        data["video_clip_path"] = payload["video_clip_path"]
    if payload.get("metadata") and isinstance(payload.get("metadata"), dict):
        existing_meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        existing_meta.update(payload["metadata"])
        data["metadata"] = existing_meta

    event.payload = json.dumps(data, default=str)


async def _find_event_by_external_id(session, external_event_id: str) -> Event | None:
    statement = select(Event).where(Event.payload.contains(external_event_id)).order_by(Event.created_at.desc())
    return (await session.execute(statement)).scalars().first()


@router.post("/detection", response_model=DetectionIngestResponse, dependencies=[Depends(require_ai_auth)])
async def post_detection(payload: DetectionCreate, service=Depends(get_ai_integration_service)) -> DetectionIngestResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        return await service.ingest_detection(session, payload)


@router.post("/batch", response_model=AIBatchSummaryResponse, dependencies=[Depends(require_ai_auth)])
async def post_batch(payload: DetectionBatchRequest, service=Depends(get_ai_integration_service)) -> AIBatchSummaryResponse:
    return await service.ingest_batch(payload)


@router.post("/heartbeat", response_model=AIWorkerResponse, dependencies=[Depends(require_ai_auth)])
async def post_heartbeat(payload: AIWorkerHeartbeatRequest, service=Depends(get_ai_integration_service)) -> AIWorkerResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        return await service.heartbeat(session, payload)


@router.post("/snapshot", response_model=DetectionMediaResponse, dependencies=[Depends(require_ai_auth)])
async def post_snapshot(payload: DetectionMediaUpdateRequest, service=Depends(get_ai_integration_service)) -> DetectionMediaResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        return await service.record_snapshot(session, payload)


@router.post("/video", response_model=DetectionMediaResponse, dependencies=[Depends(require_ai_auth)])
async def post_video(payload: DetectionMediaUpdateRequest, service=Depends(get_ai_integration_service)) -> DetectionMediaResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        return await service.record_video(session, payload)


@router.post("/events", dependencies=[Depends(require_ai_auth)])
async def post_event_compat(payload: dict[str, Any], request: Request) -> dict[str, str]:
    camera_code = str(payload.get("camera_id") or payload.get("camera_code") or "").strip()
    confidence = _coerce_float(payload.get("confidence"))
    severity = str(payload.get("severity") or "info").strip().lower() or "info"

    async with AsyncSessionLocal() as session:
        camera_id = None
        if camera_code:
            camera = await CameraRepository().get_by_camera_code(session, camera_code)
            if camera is not None:
                camera_id = camera.id

        event_type = _coerce_event_type(payload.get("event_type"))
        event = await EventRepository().create(
            session,
            {
                "camera_id": camera_id,
                "event_type": event_type,
                "source": "ai-engine",
                "severity": severity,
                "confidence": confidence,
                "payload": json.dumps(payload, default=str),
            },
        )

        alert = await AlertRepository().create(
            session,
            {
                "camera_id": camera_id,
                "event_id": event.id,
                "title": _alert_title(payload, event_type),
                "description": str(payload.get("rule_name") or payload.get("event_type") or "AI event").strip() or "AI event",
                "severity": _coerce_alert_severity(severity),
                "status": AlertStatus.OPEN,
            },
        )
        await session.commit()

    manager = getattr(request.app.state, "websocket_manager", None)
    if manager is not None:
        await manager.broadcast(
            "new_alert",
            {
                "alert": {
                    "id": str(alert.id),
                    "title": alert.title,
                    "severity": alert.severity.value,
                    "status": alert.status.value,
                }
            },
        )

    return {"status": "ok", "event_id": str(event.id)}


@router.post("/snapshots", dependencies=[Depends(require_ai_auth)])
async def post_snapshot_compat(payload: dict[str, Any], service=Depends(get_ai_integration_service)) -> dict[str, str]:
    detection_id = payload.get("detection_id")
    if detection_id:
        parsed = DetectionMediaUpdateRequest.model_validate(payload)
        async with AsyncSessionLocal() as session:
            await service.record_snapshot(session, parsed)
        return {"status": "ok"}

    external_event_id = str(payload.get("event_id") or "").strip()
    if external_event_id:
        async with AsyncSessionLocal() as session:
            event = await _find_event_by_external_id(session, external_event_id)
            if event is not None:
                _merge_event_payload(event, payload)
                await session.commit()
                return {"status": "ok"}

    return {"status": "accepted"}


@router.post("/videos", dependencies=[Depends(require_ai_auth)])
async def post_video_compat(payload: dict[str, Any], service=Depends(get_ai_integration_service)) -> dict[str, str]:
    detection_id = payload.get("detection_id")
    if detection_id:
        parsed = DetectionMediaUpdateRequest.model_validate(payload)
        async with AsyncSessionLocal() as session:
            await service.record_video(session, parsed)
        return {"status": "ok"}

    external_event_id = str(payload.get("event_id") or "").strip()
    if external_event_id:
        async with AsyncSessionLocal() as session:
            event = await _find_event_by_external_id(session, external_event_id)
            if event is not None:
                _merge_event_payload(event, payload)
                await session.commit()
                return {"status": "ok"}

    return {"status": "accepted"}


@router.get("/status", response_model=AIServiceStatusResponse, dependencies=[Depends(require_ai_auth)])
async def get_status(service=Depends(get_ai_integration_service)) -> AIServiceStatusResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        return await service.status(session)


@router.get("/workers", response_model=AIWorkerListResponse, dependencies=[Depends(require_ai_auth)])
async def get_workers(page: int = Query(default=1, ge=1), size: int = Query(default=20, ge=1, le=100), service=Depends(get_ai_integration_service)) -> AIWorkerListResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        items, meta = await service.workers(session, page=page, size=size)
        return AIWorkerListResponse(items=items, meta=meta)


@router.get("/statistics", response_model=AIStatisticsResponse, dependencies=[Depends(require_ai_auth)])
async def get_statistics(service=Depends(get_ai_integration_service)) -> AIStatisticsResponse:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        return await service.statistics(session)


@router.websocket("/ws/{channel}")
async def websocket_channel(websocket: WebSocket, channel: str) -> None:
    if channel not in ALLOWED_WEBSOCKET_CHANNELS:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        decode_token(token)
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    manager = websocket.app.state.websocket_manager
    await manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(channel, websocket)