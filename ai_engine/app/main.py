from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config.settings import get_settings
from app.health.router import router as health_router
from app.logging.setup import configure_logging
from app.storage.paths import ensure_storage_paths
from app.workers.manager import WorkerManager
from app.workers.supervisor import WorkerSupervisor


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    ensure_storage_paths(settings)

    worker_manager = WorkerManager(settings=settings)
    supervisor = WorkerSupervisor(manager=worker_manager)

    app.state.settings = settings
    app.state.worker_manager = worker_manager
    app.state.worker_supervisor = supervisor

    await supervisor.start()
    try:
        yield
    finally:
        await supervisor.stop()


app = FastAPI(title="AI Engine", version="1.0.0", lifespan=lifespan)
app.include_router(health_router)
