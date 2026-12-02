"""Health endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_health_service
from app.database.session import get_db, get_redis_client

router = APIRouter()


@router.get("/health", summary="Health check")
async def health(session=Depends(get_db), redis_client=Depends(get_redis_client), health_service=Depends(get_health_service)):
    return await health_service.build_health(session, redis_client)


@router.get("/ready", summary="Readiness check")
async def ready(session=Depends(get_db), redis_client=Depends(get_redis_client), health_service=Depends(get_health_service)):
    return await health_service.build_health(session, redis_client)


@router.get("/live", summary="Liveness check")
async def live(request: Request) -> dict[str, str]:
    settings = request.app.state.settings
    return {"status": "ok", "app_name": settings.app_name, "version": settings.app_version, "environment": settings.environment}