"""Health service."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import Settings
from app.schemas.health import HealthCheckResponse, ServiceHealth


class HealthService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def build_health(self, session: AsyncSession, redis_client) -> HealthCheckResponse:
        database_health = await self._database_health(session)
        redis_health = await self._redis_health(redis_client)
        return HealthCheckResponse(
            app_name=self.settings.app_name,
            version=self.settings.app_version,
            environment=self.settings.environment,
            database=database_health,
            redis=redis_health,
        )

    async def _database_health(self, session: AsyncSession) -> ServiceHealth:
        try:
            await session.execute(text("SELECT 1"))
            return ServiceHealth(status="ok")
        except Exception as exc:  # pragma: no cover - defensive probe
            return ServiceHealth(status="error", detail=str(exc))

    async def _redis_health(self, redis_client) -> ServiceHealth:
        if redis_client is None:
            return ServiceHealth(status="disabled", detail="Redis client not configured")
        try:
            await redis_client.ping()
            return ServiceHealth(status="ok")
        except Exception as exc:  # pragma: no cover - defensive probe
            return ServiceHealth(status="error", detail=str(exc))