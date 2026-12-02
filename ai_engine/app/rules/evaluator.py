from __future__ import annotations

from datetime import datetime

from app.rules.manager import RuleManager
from app.rules.models import RuleContext, RuleEvent, RuleResult, TrackZoneState
from app.tracking.models import TrackedDetection
from app.zones.models import Zone


class RuleEvaluator:
    def __init__(self, rule_manager: RuleManager) -> None:
        self.rule_manager = rule_manager

    def evaluate(
        self,
        context: RuleContext,
        state_by_track: dict[int, TrackZoneState],
        previous_occupancy: dict[str, int],
    ) -> tuple[list[RuleResult], dict[str, int]]:
        results: list[RuleResult] = []
        events: list[RuleEvent] = []

        current_track_ids = {det.track_id for det in context.tracked_detections}
        for track_id, state in list(state_by_track.items()):
            if track_id not in current_track_ids:
                state.previous_zone_id = state.current_zone_id
                state.current_zone_id = None

        occupancy_now: dict[str, int] = {}
        for det in context.tracked_detections:
            zones = context.zone_hits.get(det.track_id, [])
            chosen = self._choose_zone(zones)
            if chosen is not None:
                occupancy_now[chosen.zone_id] = occupancy_now.get(chosen.zone_id, 0) + 1
            events.extend(self._evaluate_track_rules(context.camera_id, det, chosen, context.timestamp, state_by_track))

        events.extend(self._evaluate_occupancy_rules(context.camera_id, context.timestamp, occupancy_now, previous_occupancy))

        for name in self.rule_manager.rules.keys():
            matched = any(event.event_type == name for event in events)
            results.append(RuleResult(rule_name=name, matched=matched, events=[evt for evt in events if evt.event_type == name]))

        return results, occupancy_now

    @staticmethod
    def _choose_zone(zones: list[Zone]) -> Zone | None:
        if not zones:
            return None
        return sorted(zones, key=lambda item: item.priority, reverse=True)[0]

    def _evaluate_track_rules(
        self,
        camera_id: str,
        det: TrackedDetection,
        zone: Zone | None,
        timestamp: datetime,
        state_by_track: dict[int, TrackZoneState],
    ) -> list[RuleEvent]:
        state = state_by_track.setdefault(det.track_id, TrackZoneState(track_id=det.track_id))
        events: list[RuleEvent] = []

        prev_zone = state.current_zone_id
        new_zone = zone.zone_id if zone is not None else None

        if prev_zone != new_zone:
            if prev_zone is not None and self.rule_manager.is_enabled("person_exits_zone"):
                duration = 0.0
                if state.entry_time is not None:
                    duration = max(0.0, (timestamp - state.entry_time).total_seconds())
                events.append(
                    RuleEvent(
                        event_type="person_exits_zone",
                        camera_id=camera_id,
                        track_id=det.track_id,
                        zone_id=prev_zone,
                        timestamp=timestamp,
                        duration=duration,
                        confidence=det.confidence,
                        severity="medium",
                        metadata={"class_name": det.class_name},
                    )
                )
                state.exit_time = timestamp

            if new_zone is not None and self.rule_manager.is_enabled("person_enters_zone"):
                events.append(
                    RuleEvent(
                        event_type="person_enters_zone",
                        camera_id=camera_id,
                        track_id=det.track_id,
                        zone_id=new_zone,
                        timestamp=timestamp,
                        duration=0.0,
                        confidence=det.confidence,
                        severity="medium",
                        metadata={"class_name": det.class_name},
                    )
                )
                state.entry_time = timestamp
                state.last_stay_event_at = None

            state.previous_zone_id = prev_zone
            state.current_zone_id = new_zone

        if new_zone is not None:
            if state.entry_time is not None:
                state.time_inside_seconds = max(0.0, (timestamp - state.entry_time).total_seconds())
            if self.rule_manager.is_enabled("person_inside_zone"):
                events.append(
                    RuleEvent(
                        event_type="person_inside_zone",
                        camera_id=camera_id,
                        track_id=det.track_id,
                        zone_id=new_zone,
                        timestamp=timestamp,
                        duration=state.time_inside_seconds,
                        confidence=det.confidence,
                        severity="info",
                        metadata={"class_name": det.class_name},
                    )
                )

            if self.rule_manager.is_enabled("person_stays_longer_than"):
                params = self.rule_manager.params("person_stays_longer_than")
                threshold = float(params.get("threshold_seconds", 10.0))
                cooldown = float(params.get("cooldown_seconds", 5.0))
                should_emit = state.time_inside_seconds >= threshold
                if should_emit:
                    if state.last_stay_event_at is None or (timestamp - state.last_stay_event_at).total_seconds() >= cooldown:
                        events.append(
                            RuleEvent(
                                event_type="person_stays_longer_than",
                                camera_id=camera_id,
                                track_id=det.track_id,
                                zone_id=new_zone,
                                timestamp=timestamp,
                                duration=state.time_inside_seconds,
                                confidence=det.confidence,
                                severity="high",
                                metadata={"threshold_seconds": threshold, "class_name": det.class_name},
                            )
                        )
                        state.last_stay_event_at = timestamp

        return events

    def _evaluate_occupancy_rules(
        self,
        camera_id: str,
        timestamp: datetime,
        occupancy_now: dict[str, int],
        previous_occupancy: dict[str, int],
    ) -> list[RuleEvent]:
        events: list[RuleEvent] = []

        if self.rule_manager.is_enabled("maximum_occupancy"):
            max_limit = int(self.rule_manager.params("maximum_occupancy").get("limit", 10))
            for zone_id, count in occupancy_now.items():
                prev = previous_occupancy.get(zone_id, 0)
                if count > max_limit and prev <= max_limit:
                    events.append(
                        RuleEvent(
                            event_type="maximum_occupancy",
                            camera_id=camera_id,
                            zone_id=zone_id,
                            timestamp=timestamp,
                            duration=0.0,
                            confidence=1.0,
                            severity="high",
                            metadata={"count": count, "limit": max_limit},
                        )
                    )

        if self.rule_manager.is_enabled("minimum_occupancy"):
            minimum = int(self.rule_manager.params("minimum_occupancy").get("minimum", 0))
            all_zone_ids = set(previous_occupancy.keys()) | set(occupancy_now.keys())
            for zone_id in all_zone_ids:
                count = occupancy_now.get(zone_id, 0)
                prev = previous_occupancy.get(zone_id, 0)
                if count < minimum and prev >= minimum:
                    events.append(
                        RuleEvent(
                            event_type="minimum_occupancy",
                            camera_id=camera_id,
                            zone_id=zone_id,
                            timestamp=timestamp,
                            duration=0.0,
                            confidence=1.0,
                            severity="medium",
                            metadata={"count": count, "minimum": minimum},
                        )
                    )

        return events
