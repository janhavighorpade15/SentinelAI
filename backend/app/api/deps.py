"""FastAPI dependencies for authentication and services."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.core.constants import TOKEN_TYPE_ACCESS
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import TokenError, decode_token
from app.database.session import get_db, get_redis_client
from app.models.ai_worker import AIWorkerStatus
from app.models.user import User
from app.schemas.ai_worker import AIWorkerHeartbeatRequest
from app.repositories.user import UserRepository
from app.services.alert import AlertService
from app.services.ai_integration import AIIntegrationService
from app.services.ai_worker import AIWorkerService
from app.services.auth import AuthService, TokenRevocationService
from app.services.camera import CameraService
from app.services.event import EventService
from app.services.health import HealthService
from app.services.detection import DetectionService
from app.services.evidence import EvidenceService
from app.services.user import UserService

http_bearer = HTTPBearer(auto_error=False)
ai_api_key_header = APIKeyHeader(name="X-AI-API-Key", auto_error=False)


def get_settings_dependency():
    return get_settings()


def get_user_repository() -> UserRepository:
    return UserRepository()


def get_user_service() -> UserService:
    return UserService()


def get_camera_service() -> CameraService:
    return CameraService()


def get_alert_service() -> AlertService:
    return AlertService(settings=get_settings())


def get_event_service() -> EventService:
    return EventService()


def get_auth_service(redis_client=Depends(get_redis_client)) -> AuthService:
    return AuthService(revocation_service=TokenRevocationService(redis_client))


def get_health_service(settings=Depends(get_settings_dependency)) -> HealthService:
    return HealthService(settings)


def get_detection_service() -> DetectionService:
    return DetectionService()


def get_evidence_service(settings=Depends(get_settings_dependency)) -> EvidenceService:
    return EvidenceService(settings=settings)


def get_ai_worker_service(request: Request, settings=Depends(get_settings_dependency)) -> AIWorkerService:
    return AIWorkerService(settings=settings, websocket_manager=getattr(request.app.state, "websocket_manager", None))


def get_ai_integration_service(request: Request, settings=Depends(get_settings_dependency)) -> AIIntegrationService:
    return AIIntegrationService(settings=settings, websocket_manager=getattr(request.app.state, "websocket_manager", None), worker_service=get_ai_worker_service(request, settings), detection_service=get_detection_service())


async def require_ai_auth(
    api_key: str | None = Depends(ai_api_key_header),
    credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer),
    settings=Depends(get_settings_dependency),
) -> None:
    if api_key and api_key == settings.ai_api_key:
        return

    if credentials is not None and credentials.scheme.lower() == "bearer":
        try:
            payload = decode_token(credentials.credentials)
        except TokenError as exc:
            raise AuthenticationError("Invalid AI integration credentials") from exc
        if payload.get("type") == TOKEN_TYPE_ACCESS:
            return

    raise AuthenticationError("Invalid AI integration credentials")


async def get_token_payload(credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer)) -> dict[str, object]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError()
    try:
        payload = decode_token(credentials.credentials)
    except TokenError as exc:
        raise AuthenticationError("Invalid access token") from exc
    if payload.get("type") != TOKEN_TYPE_ACCESS:
        raise AuthenticationError("Invalid access token")
    return payload


async def get_current_user(session: AsyncSession = Depends(get_db), payload: dict[str, object] = Depends(get_token_payload)) -> User:
    user_id = payload.get("sub")
    if user_id is None:
        raise AuthenticationError()
    user = await get_user_repository().get(session, UUID(str(user_id)))
    if user is None or user.is_deleted or not user.is_active:
        raise AuthenticationError()
    return user


def require_roles(*roles: str) -> Callable:
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.is_superuser:
            return current_user
        user_roles = {role.name for role in current_user.roles}
        if not user_roles.intersection(set(roles)):
            raise AuthorizationError()
        return current_user

    return dependency