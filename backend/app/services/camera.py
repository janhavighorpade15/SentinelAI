"""Camera service."""

from __future__ import annotations

from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, ConflictError
from app.models.camera import Camera
from app.repositories.camera import CameraRepository
from app.schemas.camera import CameraConnectionTestResponse, CameraHealthResponse, CameraStatusResponse
from app.services.base import CRUDService
from app.services.camera_connection import CameraConnectionService
from app.services.camera_health import CameraHealthService
from app.services.camera_validator import CameraValidator, PlaceholderCameraValidator
from app.utils.rtsp import is_valid_rtsp_url
from app.schemas.common import PaginationMeta


class CameraService(CRUDService):
    def __init__(
        self,
        repository: CameraRepository | None = None,
        validator: CameraValidator | None = None,
        connection_service: CameraConnectionService | None = None,
        health_service: CameraHealthService | None = None,
    ) -> None:
        super().__init__(repository or CameraRepository())
        self.camera_repository = self.repository
        self.validator = validator or PlaceholderCameraValidator()
        self.connection_service = connection_service or CameraConnectionService(self.validator)
        self.health_service = health_service or CameraHealthService()

    async def create(self, session: AsyncSession, payload: Mapping[str, object]) -> Camera:
        data = dict(payload)
        await self._ensure_unique(session, data)
        self._validate_rtsp_payload(data)
        password = data.pop("password", None)
        camera = await self.camera_repository.create(session, data)
        camera.set_password(str(password) if password else None)
        await session.commit()
        await session.refresh(camera)
        return camera

    async def update(self, session: AsyncSession, object_id: UUID, payload: Mapping[str, object]) -> Camera:
        data = dict(payload)
        camera = await self.get(session, object_id)
        await self._ensure_unique(session, data, exclude_id=object_id)
        self._validate_rtsp_payload(data, allow_missing=True)
        password = data.pop("password", None) if "password" in data else None
        updated_camera = await self.camera_repository.update(session, camera, data)
        if "password" in payload:
            updated_camera.set_password(str(password) if password else None)
        await session.commit()
        await session.refresh(updated_camera)
        return updated_camera

    async def delete(self, session: AsyncSession, object_id: UUID) -> Camera:
        camera = await self.get(session, object_id)
        deleted_camera = await self.camera_repository.soft_delete(session, camera)
        await session.commit()
        return deleted_camera

    async def list_cameras(
        self,
        session: AsyncSession,
        *,
        filters: Mapping[str, object] | None = None,
        page: int = 1,
        size: int = 20,
        order_by: str = "-created_at",
        search: str | None = None,
    ) -> tuple[list[Camera], PaginationMeta]:
        items, total = await self.camera_repository.list(session, filters=filters, page=page, size=size, order_by=order_by, search=search)
        total_pages = max((total + size - 1) // size, 1) if total else 1
        return items, PaginationMeta(page=page, size=size, total=total, total_pages=total_pages)

    async def get_status(self, session: AsyncSession, camera_id: UUID) -> CameraStatusResponse:
        camera = await self.get(session, camera_id)
        return self.health_service.build_status_response(camera)

    async def list_statuses(self, session: AsyncSession) -> list[CameraStatusResponse]:
        cameras, _ = await self.camera_repository.list(session, page=1, size=10_000)
        return [self.health_service.build_status_response(camera) for camera in cameras]

    async def get_health(self, session: AsyncSession, camera_id: UUID) -> CameraHealthResponse:
        camera = await self.get(session, camera_id)
        probe = None
        if camera.rtsp_url:
            probe = await self.connection_service.test_connection(camera.rtsp_url, camera.username, camera.get_password(), camera.port)
        health = self.health_service.build_health_response(camera, probe)
        camera.health_score = health.health_percentage
        camera.health_status = health.health_level
        await session.commit()
        return health

    async def test_connection(self, payload: Mapping[str, object]) -> CameraConnectionTestResponse:
        data = dict(payload)
        result = await self.connection_service.test_connection(
            str(data["rtsp_url"]),
            username=str(data.get("username")) if data.get("username") is not None else None,
            password=str(data.get("password")) if data.get("password") is not None else None,
            port=int(data["port"]) if data.get("port") is not None else None,
        )
        return CameraConnectionTestResponse(status=result.status, detail=result.detail)

    def validate_rtsp(self, rtsp_url: str) -> bool:
        return is_valid_rtsp_url(rtsp_url)

    async def _ensure_unique(self, session: AsyncSession, data: Mapping[str, object], *, exclude_id: UUID | None = None) -> None:
        camera_code = data.get("camera_code")
        if camera_code and await self.camera_repository.exists_by_camera_code(session, str(camera_code), exclude_id=exclude_id):
            raise ConflictError("Duplicate camera code")

        ip_address = data.get("ip_address")
        if ip_address and await self.camera_repository.exists_by_ip_address(session, str(ip_address), exclude_id=exclude_id):
            raise ConflictError("Duplicate IP address")

        rtsp_url = data.get("rtsp_url")
        if rtsp_url and await self.camera_repository.exists_by_rtsp_url(session, str(rtsp_url), exclude_id=exclude_id):
            raise ConflictError("Duplicate RTSP URL")

    def _validate_rtsp_payload(self, data: Mapping[str, object], *, allow_missing: bool = False) -> None:
        rtsp_url = data.get("rtsp_url")
        if rtsp_url is None and allow_missing:
            return
        if not rtsp_url or not is_valid_rtsp_url(str(rtsp_url)):
            raise BusinessRuleError("Invalid RTSP URL")