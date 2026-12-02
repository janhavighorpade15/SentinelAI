from __future__ import annotations

from fastapi import APIRouter, Request

from app.health.service import HealthService

router = APIRouter()


@router.get("/health")
async def health(request: Request) -> dict[str, object]:
    manager = request.app.state.worker_manager
    camera_metrics = manager.camera_manager.aggregate_health()
    backend_ok = True
    status = "ok" if camera_metrics.get("offline_cameras", 0) == 0 else "degraded"
    return {
        "status": status,
        "backend_connectivity": backend_ok,
        "camera": camera_metrics,
    }


@router.get("/ready")
async def ready(request: Request) -> dict[str, bool]:
    manager = request.app.state.worker_manager
    all_running = manager.running_workers() == manager.running_cameras()
    return {"ready": all_running}


@router.get("/metrics")
async def metrics(request: Request) -> dict[str, object]:
    manager = request.app.state.worker_manager
    settings = request.app.state.settings
    backend_ok = True

    service = HealthService(settings=settings)
    return service.metrics(
        running_cameras=manager.running_cameras(),
        running_workers=manager.running_workers(),
        backend_ok=backend_ok,
        camera_manager=manager.camera_manager,
        tracking_metrics=manager.tracking_metrics(),
        zone_metrics=manager.zone_metrics(),
        rule_metrics=manager.rule_metrics(),
        backend_metrics=manager.backend_metrics(),
    )
