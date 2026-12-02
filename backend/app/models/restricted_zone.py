"""Restricted zone model."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import AuditMixin, Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class RestrictedZone(UUIDPrimaryKeyMixin, TimestampMixin, AuditMixin, SoftDeleteMixin, Base):
    """Configuration for a camera zone monitored by future AI services."""

    __tablename__ = "restricted_zones"
    __table_args__ = (
        UniqueConstraint("camera_id", "name", name="uq_restricted_zones_camera_name"),
    )

    camera_id: Mapped[UUID] = mapped_column(ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    polygon: Mapped[str] = mapped_column(String(4000), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    camera = relationship("Camera", back_populates="restricted_zones", lazy="selectin")
    detections = relationship("Detection", back_populates="zone", lazy="selectin")
