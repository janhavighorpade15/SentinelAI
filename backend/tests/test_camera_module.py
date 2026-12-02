from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.api.deps import require_roles
from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.models.camera import Camera, CameraHealthStatus, CameraStatus, CameraStreamType
from app.schemas.camera import CameraConnectionTestRequest
from app.services.camera import CameraService
from app.services.camera_connection import CameraConnectionService
from app.services.camera_health import CameraHealthService
from app.services.camera_validator import PlaceholderCameraValidator


@dataclass
class FakeSession:
    committed: bool = False
    refreshed: list[UUID] = field(default_factory=list)

    async def commit(self) -> None:
        self.committed = True

    async def refresh(self, obj) -> None:
        self.refreshed.append(obj.id)


@dataclass
class FakeCameraRepository:
    model = Camera
    store: dict[UUID, Camera] = field(default_factory=dict)

    async def create(self, session, obj_in):
        camera = Camera(**obj_in)
        camera.id = uuid4()
        self.store[camera.id] = camera
        return camera

    async def update(self, session, db_obj, obj_in):
        for key, value in obj_in.items():
            if value is not None:
                setattr(db_obj, key, value)
        self.store[db_obj.id] = db_obj
        return db_obj

    async def soft_delete(self, session, db_obj):
        db_obj.soft_delete()
        self.store[db_obj.id] = db_obj
        return db_obj

    async def get(self, session, object_id, include_deleted=False):
        camera = self.store.get(object_id)
        if camera is None:
            return None
        if camera.is_deleted and not include_deleted:
            return None
        return camera

    async def list(self, session, *, filters=None, page=1, size=20, order_by="-created_at", search=None, include_deleted=False):
        items = [camera for camera in self.store.values() if include_deleted or not camera.is_deleted]
        total = len(items)
        start = (page - 1) * size
        end = start + size
        return items[start:end], total

    async def exists_by_camera_code(self, session, camera_code, *, exclude_id=None):
        return any(camera.camera_code == camera_code and camera.id != exclude_id for camera in self.store.values())

    async def exists_by_ip_address(self, session, ip_address, *, exclude_id=None):
        return any(camera.ip_address == ip_address and camera.id != exclude_id for camera in self.store.values())

    async def exists_by_rtsp_url(self, session, rtsp_url, *, exclude_id=None):
        return any(camera.rtsp_url == rtsp_url and camera.id != exclude_id for camera in self.store.values())


def build_camera_payload(**overrides):
    payload = {
        "camera_code": "CAM-001",
        "name": "Lobby Camera",
        "location": "Lobby",
        "building": "HQ",
        "floor": "1",
        "department": "Security",
        "manufacturer": "Axis",
        "model": "P3265",
        "ip_address": "10.0.0.10",
        "rtsp_url": "rtsp://camera.local/stream",
        "http_url": "http://camera.local",
        "username": "admin",
        "password": "StrongPass123!",
        "port": 554,
        "resolution": "1920x1080",
        "fps": 25,
        "codec": "h264",
        "timezone": "UTC",
        "status": CameraStatus.ONLINE,
        "health_status": CameraHealthStatus.HEALTHY,
        "is_active": True,
        "is_recording": True,
        "stream_type": CameraStreamType.RTSP,
        "group_name": "Reception",
        "tags": ["Indoor", "Critical"],
        "recording_enabled": True,
        "ai_enabled": True,
        "alert_enabled": True,
        "snapshot_enabled": True,
        "motion_detection_enabled": True,
        "retention_days": 30,
        "health_score": 90,
        "description": "Main lobby camera",
    }
    payload.update(overrides)
    return payload


def build_camera_model_payload(**overrides):
    payload = build_camera_payload()
    payload.pop("password", None)
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_create_camera() -> None:
    session = FakeSession()
    service = CameraService(repository=FakeCameraRepository(), validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    camera = await service.create(session, build_camera_payload())

    assert session.committed is True
    assert camera.camera_code == "CAM-001"
    assert camera.get_password() == "StrongPass123!"
    assert camera.masked_rtsp_url == "rtsp://camera.local/stream"


@pytest.mark.asyncio
async def test_update_camera() -> None:
    session = FakeSession()
    repository = FakeCameraRepository()
    existing = Camera(**build_camera_model_payload())
    existing.id = uuid4()
    repository.store[existing.id] = existing
    service = CameraService(repository=repository, validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    updated = await service.update(session, existing.id, {"name": "Updated Lobby", "health_score": 75})

    assert session.committed is True
    assert updated.name == "Updated Lobby"
    assert updated.health_score == 75


@pytest.mark.asyncio
async def test_delete_camera() -> None:
    session = FakeSession()
    repository = FakeCameraRepository()
    existing = Camera(**build_camera_model_payload())
    existing.id = uuid4()
    repository.store[existing.id] = existing
    service = CameraService(repository=repository, validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    deleted = await service.delete(session, existing.id)

    assert session.committed is True
    assert deleted.is_deleted is True


@pytest.mark.asyncio
async def test_get_camera() -> None:
    session = FakeSession()
    repository = FakeCameraRepository()
    existing = Camera(**build_camera_model_payload())
    existing.id = uuid4()
    repository.store[existing.id] = existing
    service = CameraService(repository=repository, validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    camera = await service.get(session, existing.id)

    assert camera.id == existing.id
    assert camera.camera_code == "CAM-001"


@pytest.mark.asyncio
async def test_pagination() -> None:
    session = FakeSession()
    repository = FakeCameraRepository()
    for suffix in range(3):
        camera = Camera(**build_camera_model_payload(camera_code=f"CAM-00{suffix + 1}", ip_address=f"10.0.0.{suffix + 10}"))
        camera.id = uuid4()
        repository.store[camera.id] = camera
    service = CameraService(repository=repository, validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    items, meta = await service.list_cameras(session, page=1, size=2)

    assert len(items) == 2
    assert meta.total == 3
    assert meta.total_pages == 2


@pytest.mark.asyncio
async def test_validation_and_connection_test() -> None:
    service = CameraService(repository=FakeCameraRepository(), validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    assert service.validate_rtsp("rtsp://camera.local/stream") is True
    result = await service.test_connection(CameraConnectionTestRequest(rtsp_url="rtsp://camera.local/stream", username="admin", password="secret", port=554).model_dump())
    assert result.status == "connected"


@pytest.mark.asyncio
async def test_connection_validation_errors() -> None:
    service = CameraService(repository=FakeCameraRepository(), validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    result = await service.test_connection({"rtsp_url": "https://invalid.example.com", "username": None, "password": None, "port": None})
    assert result.status == "invalid_url"


@pytest.mark.asyncio
async def test_permission_checks() -> None:
    dependency = require_roles("administrator", "supervisor")
    allowed_user = SimpleNamespace(is_superuser=False, roles=[SimpleNamespace(name="supervisor")])
    denied_user = SimpleNamespace(is_superuser=False, roles=[SimpleNamespace(name="viewer")])

    assert await dependency(current_user=allowed_user) is allowed_user
    with pytest.raises(AuthorizationError):
        await dependency(current_user=denied_user)


@pytest.mark.asyncio
async def test_duplicate_checks() -> None:
    session = FakeSession()
    repository = FakeCameraRepository()
    existing = Camera(**build_camera_model_payload())
    existing.id = uuid4()
    repository.store[existing.id] = existing
    service = CameraService(repository=repository, validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    with pytest.raises(ConflictError):
        await service.create(session, build_camera_payload(ip_address="10.0.0.10", camera_code="CAM-002"))


@pytest.mark.asyncio
async def test_not_found_get() -> None:
    service = CameraService(repository=FakeCameraRepository(), validator=PlaceholderCameraValidator(), connection_service=CameraConnectionService(PlaceholderCameraValidator()), health_service=CameraHealthService())

    with pytest.raises(NotFoundError):
        await service.get(FakeSession(), uuid4())