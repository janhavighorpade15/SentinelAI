from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.rules.models import RuleEvent


class EventSerializer:
    def to_backend_event(self, event: RuleEvent) -> dict[str, Any]:
        return {
            "event_id": str(event.event_id),
            "event_type": event.event_type,
            "camera_id": event.camera_id,
            "track_id": event.track_id,
            "zone_id": event.zone_id,
            "timestamp": event.timestamp.astimezone(UTC).isoformat(),
            "duration": event.duration,
            "confidence": event.confidence,
            "severity": event.severity,
            "metadata": dict(event.metadata),
        }

    def to_backend_events(self, events: list[RuleEvent]) -> list[dict[str, Any]]:
        return [self.to_backend_event(event) for event in events]

    def snapshot_metadata(self, camera_id: str, track_id: int, zone_id: str, timestamp: datetime, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "camera_id": camera_id,
            "track_id": track_id,
            "zone_id": zone_id,
            "timestamp": timestamp.astimezone(UTC).isoformat(),
            "metadata": metadata or {},
        }

    def clip_metadata(
        self,
        camera_id: str,
        start_time: datetime,
        end_time: datetime,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "camera_id": camera_id,
            "start_time": start_time.astimezone(UTC).isoformat(),
            "end_time": end_time.astimezone(UTC).isoformat(),
            "duration": max(0.0, (end_time - start_time).total_seconds()),
            "metadata": metadata or {},
        }
