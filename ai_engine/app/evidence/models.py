from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class EvidenceRecord:
    event_id: str
    camera_id: str
    track_id: int
    rule_name: str
    zone_name: str
    timestamp: datetime
    snapshot_path: Path | None
    video_path: Path | None
    confidence: float
    event_type: str
    severity: str
    processing_time_ms: float
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class BufferedFrame:
    camera_id: str
    timestamp: datetime
    frame: Any


@dataclass(slots=True)
class EvidenceOverlay:
    message: str
    event_id: str
    expires_at: datetime
