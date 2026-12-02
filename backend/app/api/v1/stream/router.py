from __future__ import annotations

import base64
import binascii
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_ai_auth
from app.core.exceptions import NotFoundError
from app.database.session import AsyncSessionLocal
from app.models.camera import CameraHealthStatus, CameraStatus, CameraStreamType
from app.repositories.camera import CameraRepository
from app.schemas.stream import StreamFrameIngestRequest

router = APIRouter()


async def _require_stream_auth(request: Request) -> None:
    token = request.query_params.get("token")
    if token is not None and token:
        from app.core.security import decode_token

        try:
            decode_token(token)
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Invalid stream token") from exc
        return

    authorization = request.headers.get("Authorization", "")
    if authorization.lower().startswith("bearer "):
        from app.core.security import decode_token

        try:
            decode_token(authorization.split(" ", 1)[1].strip())
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Invalid stream token") from exc
        return

    raise HTTPException(status_code=401, detail="Missing stream token")


async def _get_camera_record(session: AsyncSession, camera_code: str):
    repository = CameraRepository()
    camera = await repository.get_by_camera_code(session, camera_code)
    if camera is None:
        raise NotFoundError("Camera not found")
    return camera


def _decode_frame_base64(frame_base64: str) -> bytes:
    normalized = frame_base64.strip()
    padding = len(normalized) % 4
    if padding:
        normalized += "=" * (4 - padding)

    try:
        return base64.b64decode(normalized, validate=False)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Invalid frame payload") from exc


@router.post("/{camera_code}/frame", dependencies=[Depends(require_ai_auth)])
async def ingest_frame(camera_code: str, payload: StreamFrameIngestRequest, request: Request) -> dict[str, str]:
    stream_manager = request.app.state.stream_manager
    frame_bytes = _decode_frame_base64(payload.frame_base64)
    stream_manager.publish_frame(camera_code, frame_bytes, payload.model_dump(mode="json"))

    async with AsyncSessionLocal() as session:
        camera = await _get_camera_record(session, camera_code)
        camera.status = CameraStatus.ONLINE
        camera.health_status = CameraHealthStatus.HEALTHY
        camera.health_score = 100
        camera.last_seen = datetime.now(timezone.utc)
        camera.stream_type = CameraStreamType.HTTP
        camera.fps = max(1, int(round(payload.fps or payload.display_fps or 1)))
        if payload.resolution:
            camera.resolution = payload.resolution
        await session.commit()

    return {"status": "ok"}


@router.get("/{camera_code}")
async def stream_mjpeg(camera_code: str, request: Request) -> StreamingResponse:
    await _require_stream_auth(request)
    stream_manager = request.app.state.stream_manager
    queue = stream_manager.subscribe(camera_code)

    async def generator():
        try:
            while True:
                frame_bytes = await queue.get()
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    + f"Content-Length: {len(frame_bytes)}\r\n\r\n".encode("ascii")
                    + frame_bytes
                    + b"\r\n"
                )
        finally:
            stream_manager.unsubscribe(camera_code, queue)

    return StreamingResponse(
        generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@router.get("/{camera_code}/mjpeg")
async def stream_mjpeg_alias(camera_code: str, request: Request) -> StreamingResponse:
    return await stream_mjpeg(camera_code, request)


@router.websocket("/{camera_code}/ws")
async def stream_websocket(websocket: WebSocket, camera_code: str) -> None:
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return

    from app.core.security import decode_token

    try:
        decode_token(token)
    except Exception:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    stream_manager = websocket.app.state.stream_manager
    queue = stream_manager.subscribe(camera_code)
    try:
        while True:
            frame_bytes = await queue.get()
            await websocket.send_bytes(frame_bytes)
    except WebSocketDisconnect:
        stream_manager.unsubscribe(camera_code, queue)
    finally:
        stream_manager.unsubscribe(camera_code, queue)
