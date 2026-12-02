"""AI detection model."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, CheckConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UUIDPrimaryKeyMixin


class Detection(UUIDPrimaryKeyMixin, Base):
    """Store an AI detection received from the external inference engine."""

    __tablename__ = "detections"
    __table_args__ = (
        CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="ck_detections_confidence_range"),
        Index("ix_detections_camera_received_at", "camera_id", "received_at"),
        Index("ix_detections_object_type", "object_type"),
        Index("ix_detections_track_id", "track_id"),
        Index("ix_detections_zone_id", "zone_id"),
        Index("ix_detections_frame_timestamp", "frame_timestamp"),
    )

    camera_id: Mapped[UUID | None] = mapped_column(ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True, index=True)
    track_id: Mapped[int] = mapped_column(Integer, nullable=False)
    object_type: Mapped[str] = mapped_column(String(120), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    bounding_box: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False)
    zone_id: Mapped[UUID | None] = mapped_column(ForeignKey("restricted_zones.id", ondelete="SET NULL"), nullable=True, index=True)
    frame_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("timezone('utc', now())"))
    snapshot_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    video_clip_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload_metadata: Mapped[dict[str, object]] = mapped_column("metadata", JSON, nullable=False, default=dict, server_default=text("'{}'::json"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("timezone('utc', now())"))

    camera = relationship("Camera", back_populates="detections", lazy="selectin")
    zone = relationship("RestrictedZone", back_populates="detections", lazy="selectin")