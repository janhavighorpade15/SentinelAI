from __future__ import annotations

from app.evidence.models import EvidenceRecord
from app.evidence.storage import EvidenceStorage


class EvidenceSerializer:
    def __init__(self, storage: EvidenceStorage) -> None:
        self.storage = storage

    def to_backend_payload(self, record: EvidenceRecord) -> dict[str, object]:
        return {
            "event_id": record.event_id,
            "camera_id": record.camera_id,
            "track_id": record.track_id,
            "rule_name": record.rule_name,
            "zone_name": record.zone_name,
            "timestamp": record.timestamp.isoformat(),
            "snapshot_path": self.storage.to_relative_path(record.snapshot_path),
            "video_clip_path": self.storage.to_relative_path(record.video_path),
            "confidence": record.confidence,
            "event_type": record.event_type,
            "severity": record.severity,
            "processing_time_ms": round(record.processing_time_ms, 2),
            "metadata": dict(record.metadata),
        }
