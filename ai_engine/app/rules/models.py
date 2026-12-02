from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.tracking.models import TrackedDetection
from app.zones.models import Zone


@dataclass(slots=True)
class RuleEvent:
    event_id: UUID = field(default_factory=uuid4)
    event_type: str = ""
    camera_id: str = ""
    track_id: int = 0
    zone_id: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    duration: float = 0.0
    confidence: float = 0.0
    severity: str = "info"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RuleContext:
    camera_id: str
    timestamp: datetime
    tracked_detections: list[TrackedDetection]
    zone_hits: dict[int, list[Zone]]


@dataclass(slots=True)
class RuleResult:
    rule_name: str
    matched: bool
    events: list[RuleEvent] = field(default_factory=list)


@dataclass(slots=True)
class TrackZoneState:
    track_id: int
    current_zone_id: str | None = None
    previous_zone_id: str | None = None
    entry_time: datetime | None = None
    exit_time: datetime | None = None
    time_inside_seconds: float = 0.0
    last_stay_event_at: datetime | None = None


@dataclass(slots=True)
class RuleMetrics:
    zones_loaded: int = 0
    events_generated: int = 0
    rule_evaluations: int = 0


@dataclass(slots=True)
class RuleConfig:
    name: str
    enabled: bool = True
    params: dict[str, Any] = field(default_factory=dict)
