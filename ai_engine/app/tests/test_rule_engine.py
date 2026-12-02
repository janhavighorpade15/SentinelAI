from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.rules.engine import RuleEngine
from app.rules.manager import RuleManager
from app.tracking.models import TrackedDetection
from app.zones.manager import ZoneManager
from app.zones.models import Zone


def _tracked(track_id: int, x: float, y: float, ts: datetime) -> TrackedDetection:
    return TrackedDetection(
        track_id=track_id,
        camera_id="cam-1",
        class_name="person",
        confidence=0.9,
        bounding_box=(x - 5, y - 5, x + 5, y + 5),
        center_point=(x, y),
        velocity=(0.0, 0.0),
        first_seen=ts,
        last_seen=ts,
        age=1,
        lost_frames=0,
        is_confirmed=True,
        timestamp=ts,
    )


def test_stay_longer_rule_and_occupancy_rules() -> None:
    zone = Zone(
        zone_id="z1",
        zone_name="Warning-1",
        camera_id="cam-1",
        polygon_points=[(0, 0), (100, 0), (100, 100), (0, 100)],
        zone_type="warning_area",
        priority=5,
    )

    manager = RuleManager()
    manager.set_rule_params("person_stays_longer_than", {"threshold_seconds": 1.0, "cooldown_seconds": 1.0})
    manager.set_rule_params("maximum_occupancy", {"limit": 1})
    engine = RuleEngine(zone_manager=ZoneManager([zone]), rule_manager=manager)

    t0 = datetime.now(UTC)
    engine.process("cam-1", [_tracked(1, 20, 20, t0)], timestamp=t0)

    t1 = t0 + timedelta(seconds=2)
    events = engine.process("cam-1", [_tracked(1, 21, 21, t1), _tracked(2, 30, 30, t1)], timestamp=t1)
    event_types = {event.event_type for event in events}

    assert "person_stays_longer_than" in event_types
    assert "maximum_occupancy" in event_types
