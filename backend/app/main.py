"""FastAPI application factory for SentinelAI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health.router import router as health_router
from app.api.v1.router import router as api_v1_router
from app.core.config.settings import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.session import dispose_engine, get_redis_client
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import RequestIdMiddleware
from app.middleware.security import SecurityHeadersMiddleware
from app.database.session import AsyncSessionLocal
from app.models.camera import Camera, CameraHealthStatus, CameraStatus, CameraStreamType
from app.repositories.camera import CameraRepository
from app.websocket.manager import WebSocketManager
from app.streaming.manager import LiveStreamManager


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.redis = get_redis_client()
        app.state.websocket_manager = WebSocketManager()
        app.state.stream_manager = LiveStreamManager()
        await _seed_local_webcam_camera()
        yield
        redis_client = getattr(app.state, "redis", None)
        if redis_client is not None:
            await redis_client.aclose()
        await dispose_engine()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    register_exception_handlers(app)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins or ["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        enabled=settings.rate_limit_enabled,
        requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
    app.include_router(health_router)
    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    @app.get("/")
    async def root() -> dict[str, str]:
        return {"message": f"{settings.app_name} is running"}

    return app


async def _seed_local_webcam_camera() -> None:
    async with AsyncSessionLocal() as session:
        repository = CameraRepository()
        camera = await repository.get_by_camera_code(session, "local-webcam")
        if camera is not None:
            if camera.http_url != "http://localhost:8000/api/v1/stream/local-webcam":
                camera.http_url = "http://localhost:8000/api/v1/stream/local-webcam"
            camera.status = CameraStatus.ONLINE
            camera.health_status = CameraHealthStatus.HEALTHY
            camera.stream_type = CameraStreamType.HTTP
            camera.health_score = 100
            await session.commit()
            return

        session.add(
            Camera(
                camera_code="local-webcam",
                name="Local Webcam",
                location="Local development workstation",
                building=None,
                floor=None,
                department="AI Demo",
                manufacturer="Webcam",
                model="Local Webcam",
                ip_address="127.0.0.1",
                rtsp_url="rtsp://localhost/local-webcam",
                http_url="http://localhost:8000/api/v1/stream/local-webcam",
                username=None,
                password_encrypted=None,
                port=554,
                resolution="Detected automatically",
                fps=30,
                codec="MJPEG",
                timezone="UTC",
                status=CameraStatus.ONLINE,
                health_status=CameraHealthStatus.HEALTHY,
                last_seen=None,
                is_active=True,
                is_recording=False,
                stream_type=CameraStreamType.HTTP,
                group_name="Local",
                tags=["webcam", "local"],
                recording_enabled=True,
                ai_enabled=True,
                alert_enabled=True,
                snapshot_enabled=True,
                motion_detection_enabled=True,
                retention_days=30,
                health_score=100,
                description="Local webcam demo source",
            )
        )
        await session.commit()


app = create_app()