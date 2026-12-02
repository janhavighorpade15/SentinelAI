"""Rule engine abstractions for AI-generated alert decisions."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.models.ai_worker import AIWorker
from app.models.alert import AlertSeverity
from app.models.camera import Camera, CameraStatus
from app.models.detection import Detection
from app.models.event import EventType
from app.models.restricted_zone import RestrictedZone


@dataclass(slots=True)
class DetectionContext:
    detection: Detection
    camera: Camera | None
    worker: AIWorker | None
    zone: RestrictedZone | None
    current_time: datetime


@dataclass(slots=True)
class AlertDecision:
    title: str
    description: str | None
    severity: AlertSeverity
    event_type: EventType


class AlertRule(ABC):
    """Base interface for alert rules."""

    name: str

    @abstractmethod
    async def evaluate(self, context: DetectionContext) -> AlertDecision | None:
        """Return an alert decision when the rule matches."""


class RestrictedZonePersonRule(AlertRule):
    name = "restricted_zone_person"

    async def evaluate(self, context: DetectionContext) -> AlertDecision | None:
        if context.zone is None:
            return None
        if context.detection.object_type != "person":
            return None
        return AlertDecision(
            title=f"Person detected in restricted zone: {context.zone.name}",
            description=f"Detection track {context.detection.track_id} matched restricted zone {context.zone.name}",
            severity=AlertSeverity.CRITICAL,
            event_type=EventType.RESTRICTED_ZONE,
        )


class AfterHoursMotionRule(AlertRule):
    name = "after_hours_motion"

    def __init__(self, start_hour: int = 8, end_hour: int = 18) -> None:
        self.start_hour = start_hour
        self.end_hour = end_hour

    async def evaluate(self, context: DetectionContext) -> AlertDecision | None:
        if context.detection.object_type not in {"motion", "motion_detected"}:
            return None
        hour = context.current_time.hour
        if self.start_hour <= hour < self.end_hour:
            return None
        return AlertDecision(
            title="Motion detected after office hours",
            description=f"Motion detection at {context.current_time.isoformat()} outside configured hours",
            severity=AlertSeverity.MEDIUM,
            event_type=EventType.MOTION_DETECTED,
        )


class CameraOfflineRule(AlertRule):
    name = "camera_offline"

    async def evaluate(self, context: DetectionContext) -> AlertDecision | None:
        if context.camera is None or context.camera.status == CameraStatus.ONLINE:
            return None
        return AlertDecision(
            title=f"Camera offline: {context.camera.name}",
            description=f"Camera {context.camera.camera_code} is not online",
            severity=AlertSeverity.CRITICAL,
            event_type=EventType.CAMERA_OFFLINE,
        )


class AlertRuleEngine:
    """Configurable rule engine for AI detections."""

    def __init__(self, rules: list[AlertRule] | None = None) -> None:
        self.rules = rules or []

    async def evaluate(self, context: DetectionContext) -> list[AlertDecision]:
        decisions: list[AlertDecision] = []
        for rule in self.rules:
            decision = await rule.evaluate(context)
            if decision is not None:
                decisions.append(decision)
        return decisions


class DetectionEventTypeResolver:
    """Resolve detection object types to structured event types."""

    _mapping = {
        "person": EventType.PERSON_DETECTED,
        "motion": EventType.MOTION_DETECTED,
        "motion_detected": EventType.MOTION_DETECTED,
        "door_touch": EventType.DOOR_TOUCH,
        "camera_offline": EventType.CAMERA_OFFLINE,
        "camera_online": EventType.CAMERA_ONLINE,
        "fire": EventType.FIRE,
        "smoke": EventType.SMOKE,
        "helmet": EventType.HELMET,
        "ppe": EventType.PPE,
        "vehicle": EventType.VEHICLE,
    }

    def resolve(self, detection: Detection, *, camera: Camera | None = None) -> EventType:
        if detection.zone_id is not None and detection.object_type == "person":
            return EventType.RESTRICTED_ZONE
        if camera is not None and camera.status == CameraStatus.OFFLINE:
            return EventType.CAMERA_OFFLINE
        return self._mapping.get(detection.object_type, EventType.UNKNOWN)


def build_default_alert_rule_engine() -> AlertRuleEngine:
    """Build a default rule engine with a conservative rule set."""

    return AlertRuleEngine(
        rules=[
            RestrictedZonePersonRule(),
            AfterHoursMotionRule(),
            CameraOfflineRule(),
        ]
    )