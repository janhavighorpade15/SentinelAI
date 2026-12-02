from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from app.logging.logger import get_logger
from app.rules.evaluator import RuleEvaluator
from app.rules.manager import RuleManager
from app.rules.models import RuleContext, RuleEvent, RuleMetrics, TrackZoneState
from app.tracking.models import TrackedDetection
from app.zones.manager import ZoneManager

logger = get_logger("rules.engine")


class RuleEngine:
    def __init__(
        self,
        zone_manager: ZoneManager,
        rule_manager: RuleManager | None = None,
        event_sink: Callable[[list[RuleEvent]], None] | None = None,
    ) -> None:
        self.zone_manager = zone_manager
        self.rule_manager = rule_manager or RuleManager()
        self.event_sink = event_sink
        self.evaluator = RuleEvaluator(self.rule_manager)
        self.track_state: dict[str, dict[int, TrackZoneState]] = {}
        self.previous_occupancy: dict[str, dict[str, int]] = {}
        self.metrics = RuleMetrics(zones_loaded=len(self.zone_manager.zones))

    def process(
        self,
        camera_id: str,
        tracked_detections: list[TrackedDetection],
        timestamp: datetime | None = None,
    ) -> list[RuleEvent]:
        ts = timestamp or datetime.now(UTC)
        zone_hits = self.zone_manager.evaluate_tracked(camera_id, tracked_detections)
        context = RuleContext(camera_id=camera_id, timestamp=ts, tracked_detections=tracked_detections, zone_hits=zone_hits)

        state_for_camera = self.track_state.setdefault(camera_id, {})
        prev_occupancy = self.previous_occupancy.setdefault(camera_id, {})

        results, new_occupancy = self.evaluator.evaluate(context, state_for_camera, prev_occupancy)
        self.previous_occupancy[camera_id] = new_occupancy

        events: list[RuleEvent] = []
        for result in results:
            self.metrics.rule_evaluations += 1
            events.extend(result.events)

        self.metrics.events_generated += len(events)
        if events and self.event_sink is not None:
            try:
                self.event_sink(events)
            except Exception as exc:  # noqa: BLE001
                logger.error("rule_event_sink_failed", extra={"error": str(exc)})
        return events

    def reset_camera(self, camera_id: str) -> None:
        self.track_state.pop(camera_id, None)
        self.previous_occupancy.pop(camera_id, None)

    def metrics_snapshot(self) -> dict[str, int]:
        return {
            "zones_loaded": self.metrics.zones_loaded,
            "events_generated": self.metrics.events_generated,
            "rule_evaluations": self.metrics.rule_evaluations,
        }
