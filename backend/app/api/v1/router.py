"""Aggregated v1 router."""

from fastapi import APIRouter

from app.api.v1.ai.router import router as ai_router
from app.api.v1.alerts.router import router as alerts_router
from app.api.v1.auth.router import router as auth_router
from app.api.v1.cameras.router import router as cameras_router
from app.api.v1.evidence.router import router as evidence_router
from app.api.v1.events.router import router as events_router
from app.api.v1.stream.router import router as stream_router
from app.api.v1.users.router import router as users_router

router = APIRouter()
router.include_router(auth_router, prefix="/auth", tags=["auth"])
router.include_router(ai_router, prefix="/ai", tags=["ai"])
router.include_router(users_router, prefix="/users", tags=["users"])
router.include_router(cameras_router, prefix="/cameras", tags=["cameras"])
router.include_router(stream_router, prefix="/stream", tags=["stream"])
router.include_router(alerts_router, prefix="/alerts", tags=["alerts"])
router.include_router(events_router, prefix="/events", tags=["events"])
router.include_router(evidence_router, prefix="/evidence", tags=["evidence"])