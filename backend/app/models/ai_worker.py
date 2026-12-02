"""AI worker model."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, Float, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AIWorkerStatus(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


class AIWorker(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Track external AI worker instances and their heartbeats."""

    __tablename__ = "ai_workers"
    __table_args__ = (
        UniqueConstraint("worker_name", name="uq_ai_workers_worker_name"),
        Index("ix_ai_workers_status", "status"),
        Index("ix_ai_workers_last_heartbeat", "last_heartbeat"),
        Index("ix_ai_workers_host", "host"),
    )

    worker_name: Mapped[str] = mapped_column(String(120), nullable=False)
    worker_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[AIWorkerStatus] = mapped_column(Enum(AIWorkerStatus, name="ai_worker_status", native_enum=False), nullable=False, default=AIWorkerStatus.UNKNOWN)
    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    gpu_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gpu_memory: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[float | None] = mapped_column(Float, nullable=True)