"""extend_ai_integration_layer

Revision ID: extend_ai_integration_layer
Revises: extend_camera_model_enterprise
Create Date: 2026-07-01 00:00:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import inspect


revision = "extend_ai_integration_layer"
down_revision = "extend_camera_model_enterprise"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    if inspector.has_table("detections") and inspector.has_table("ai_workers"):
        return

    op.create_table(
        "detections",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("camera_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("track_id", sa.Integer(), nullable=False),
        sa.Column("object_type", sa.String(length=120), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("bounding_box", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("zone_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("frame_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc', now())"),
        ),
        sa.Column("snapshot_path", sa.Text(), nullable=True),
        sa.Column("video_clip_path", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc', now())"),
        ),
        sa.ForeignKeyConstraint(["camera_id"], ["cameras.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["zone_id"], ["restricted_zones.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="ck_detections_confidence_range"),
    )
    op.create_index("ix_detections_camera_id", "detections", ["camera_id"], unique=False)
    op.create_index("ix_detections_zone_id", "detections", ["zone_id"], unique=False)
    op.create_index("ix_detections_object_type", "detections", ["object_type"], unique=False)
    op.create_index("ix_detections_track_id", "detections", ["track_id"], unique=False)
    op.create_index("ix_detections_frame_timestamp", "detections", ["frame_timestamp"], unique=False)
    op.create_index("ix_detections_received_at", "detections", ["received_at"], unique=False)
    op.create_index("ix_detections_camera_received_at", "detections", ["camera_id", "received_at"], unique=False)

    op.create_table(
        "ai_workers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("worker_name", sa.String(length=120), nullable=False),
        sa.Column("worker_type", sa.String(length=80), nullable=False),
        sa.Column("version", sa.String(length=40), nullable=False),
        sa.Column("host", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("last_heartbeat", sa.DateTime(timezone=True), nullable=True),
        sa.Column("gpu_name", sa.String(length=255), nullable=True),
        sa.Column("gpu_memory", sa.Integer(), nullable=True),
        sa.Column("fps", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc', now())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc', now())"),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("worker_name", name="uq_ai_workers_worker_name"),
    )
    op.create_index("ix_ai_workers_worker_type", "ai_workers", ["worker_type"], unique=False)
    op.create_index("ix_ai_workers_status", "ai_workers", ["status"], unique=False)
    op.create_index("ix_ai_workers_last_heartbeat", "ai_workers", ["last_heartbeat"], unique=False)
    op.create_index("ix_ai_workers_host", "ai_workers", ["host"], unique=False)


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    if not inspector.has_table("detections") and not inspector.has_table("ai_workers"):
        return

    if inspector.has_table("ai_workers"):
        op.drop_index("ix_ai_workers_host", table_name="ai_workers")
        op.drop_index("ix_ai_workers_last_heartbeat", table_name="ai_workers")
        op.drop_index("ix_ai_workers_status", table_name="ai_workers")
        op.drop_index("ix_ai_workers_worker_type", table_name="ai_workers")
        op.drop_table("ai_workers")

    if inspector.has_table("detections"):
        op.drop_index("ix_detections_camera_received_at", table_name="detections")
        op.drop_index("ix_detections_received_at", table_name="detections")
        op.drop_index("ix_detections_frame_timestamp", table_name="detections")
        op.drop_index("ix_detections_track_id", table_name="detections")
        op.drop_index("ix_detections_object_type", table_name="detections")
        op.drop_index("ix_detections_zone_id", table_name="detections")
        op.drop_index("ix_detections_camera_id", table_name="detections")
        op.drop_table("detections")
