"""Camera endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_camera_service, require_roles
from app.database.session import get_db
from app.models.camera import CameraHealthStatus, CameraStatus, CameraStreamType
from app.schemas.camera import (
    CameraConnectionTestRequest,
    CameraConnectionTestResponse,
    CameraCreate,
    CameraHealthResponse,
    CameraListResponse,
    CameraResponse,
    CameraStatusResponse,
    CameraUpdate,
)

router = APIRouter()


def camera_read_permission():
    return require_roles("administrator", "supervisor", "security_officer", "viewer")


def camera_write_permission():
    return require_roles("administrator", "supervisor")


def camera_admin_permission():
    return require_roles("administrator")


@router.post("", response_model=CameraResponse, dependencies=[Depends(camera_admin_permission())])
async def create_camera(payload: CameraCreate, session=Depends(get_db), service=Depends(get_camera_service)) -> CameraResponse:
    return await service.create(session, payload.model_dump())


@router.get("", response_model=CameraListResponse, dependencies=[Depends(camera_read_permission())])
async def list_cameras(
    session=Depends(get_db),
    service=Depends(get_camera_service),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    sort_by: str = Query(default="-created_at"),
    group_name: str | None = None,
    status: CameraStatus | None = None,
    health_status: CameraHealthStatus | None = None,
    is_active: bool | None = None,
    is_recording: bool | None = None,
    stream_type: CameraStreamType | None = None,
) -> CameraListResponse:
    filters = {
        "group_name": group_name,
        "status": status,
        "health_status": health_status,
        "is_active": is_active,
        "is_recording": is_recording,
        "stream_type": stream_type,
    }
    items, meta = await service.list_cameras(session, filters={k: v for k, v in filters.items() if v is not None}, page=page, size=size, order_by=sort_by, search=search)
    return CameraListResponse(items=items, meta=meta)


@router.post("/test-connection", response_model=CameraConnectionTestResponse, dependencies=[Depends(camera_write_permission())])
async def test_connection(payload: CameraConnectionTestRequest, service=Depends(get_camera_service)) -> CameraConnectionTestResponse:
    return await service.test_connection(payload.model_dump())


@router.get("/status/all", response_model=list[CameraStatusResponse], dependencies=[Depends(camera_read_permission())])
async def get_all_camera_status(session=Depends(get_db), service=Depends(get_camera_service)) -> list[CameraStatusResponse]:
    return await service.list_statuses(session)


@router.get("/{camera_id}", response_model=CameraResponse, dependencies=[Depends(camera_read_permission())])
async def get_camera(camera_id: UUID, session=Depends(get_db), service=Depends(get_camera_service)) -> CameraResponse:
    return await service.get(session, camera_id)


@router.put("/{camera_id}", response_model=CameraResponse, dependencies=[Depends(camera_write_permission())])
async def update_camera(camera_id: UUID, payload: CameraUpdate, session=Depends(get_db), service=Depends(get_camera_service)) -> CameraResponse:
    return await service.update(session, camera_id, payload.model_dump(exclude_unset=True))


@router.delete("/{camera_id}", dependencies=[Depends(camera_admin_permission())])
async def delete_camera(camera_id: UUID, session=Depends(get_db), service=Depends(get_camera_service)) -> dict[str, str]:
    await service.delete(session, camera_id)
    return {"message": "Camera deleted"}


@router.get("/{camera_id}/status", response_model=CameraStatusResponse, dependencies=[Depends(camera_read_permission())])
async def get_camera_status(camera_id: UUID, session=Depends(get_db), service=Depends(get_camera_service)) -> CameraStatusResponse:
    return await service.get_status(session, camera_id)


@router.get("/{camera_id}/health", response_model=CameraHealthResponse, dependencies=[Depends(camera_read_permission())])
async def camera_health(camera_id: UUID, session=Depends(get_db), service=Depends(get_camera_service)) -> CameraHealthResponse:
    return await service.get_health(session, camera_id)