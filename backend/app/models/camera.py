"""Camera model."""

from __future__ import annotations

from enum import StrEnum
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, Index, Integer, JSON, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import AuditMixin, Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.core.security import decrypt_value, encrypt_value
from app.utils.rtsp import mask_rtsp_url


class CameraStatus(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"


class CameraHealthStatus(StrEnum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class CameraStreamType(StrEnum):
    RTSP = "rtsp"
    HTTP = "http"
    HLS = "hls"
    UNKNOWN = "unknown"


class Camera(UUIDPrimaryKeyMixin, TimestampMixin, AuditMixin, SoftDeleteMixin, Base):
    """Physical or logical CCTV camera endpoint."""

    __tablename__ = "cameras"
    __table_args__ = (
        UniqueConstraint("camera_code", name="uq_cameras_camera_code"),
        UniqueConstraint("ip_address", name="uq_cameras_ip_address"),
        UniqueConstraint("rtsp_url", name="uq_cameras_rtsp_url"),
        Index("ix_cameras_group_name", "group_name"),
        Index("ix_cameras_status", "status"),
        Index("ix_cameras_health_status", "health_status"),
        Index("ix_cameras_last_seen", "last_seen"),
    )

    camera_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    building: Mapped[str | None] = mapped_column(String(255), nullable=True)
    floor: Mapped[str | None] = mapped_column(String(64), nullable=True)
    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    manufacturer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    rtsp_url: Mapped[str] = mapped_column(String(512), nullable=False)
    http_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    port: Mapped[int] = mapped_column(Integer, nullable=False, default=554, server_default=text("554"))
    resolution: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    codec: Mapped[str | None] = mapped_column(String(32), nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[CameraStatus] = mapped_column(Enum(CameraStatus, name="camera_status", native_enum=False), nullable=False, default=CameraStatus.UNKNOWN)
    health_status: Mapped[CameraHealthStatus] = mapped_column(Enum(CameraHealthStatus, name="camera_health_status", native_enum=False), nullable=False, default=CameraHealthStatus.UNKNOWN)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    is_recording: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    stream_type: Mapped[CameraStreamType] = mapped_column(Enum(CameraStreamType, name="camera_stream_type", native_enum=False), nullable=False, default=CameraStreamType.RTSP)
    group_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    recording_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    ai_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    alert_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    snapshot_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    motion_detection_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    retention_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    health_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    restricted_zones = relationship("RestrictedZone", back_populates="camera", lazy="selectin")
    detections = relationship("Detection", back_populates="camera", lazy="selectin")
    alerts = relationship("Alert", back_populates="camera", lazy="selectin")
    events = relationship("Event", back_populates="camera", lazy="selectin")

    @property
    def code(self) -> str:
        """Backward-compatible alias for camera_code."""

        return self.camera_code

    @code.setter
    def code(self, value: str) -> None:
        self.camera_code = value

    def set_password(self, password: str | None) -> None:
        self.password_encrypted = encrypt_value(password) if password else None

    def get_password(self) -> str | None:
        if self.password_encrypted is None:
            return None
        return decrypt_value(self.password_encrypted)

    @property
    def masked_rtsp_url(self) -> str:
        return mask_rtsp_url(self.rtsp_url)

    def touch_seen(self) -> None:
        self.last_seen = datetime.now(self.last_seen.tzinfo) if self.last_seen and self.last_seen.tzinfo else datetime.utcnow()
