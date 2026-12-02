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


def test_zone_entry_and_exit_events() -> None:
    zone = Zone(
        zone_id="z1",
        zone_name="Restricted-1",
        camera_id="cam-1",
        polygon_points=[(0, 0), (100, 0), (100, 100), (0, 100)],
        zone_type="restricted_area",
        priority=10,
    )
    manager = RuleManager()
    engine = RuleEngine(zone_manager=ZoneManager([zone]), rule_manager=manager)

    t0 = datetime.now(UTC)
    events1 = engine.process("cam-1", [_tracked(1, 50, 50, t0)], timestamp=t0)
    types1 = {event.event_type for event in events1}
    assert "person_enters_zone" in types1

    t1 = t0 + timedelta(seconds=1)
    events2 = engine.process("cam-1", [_tracked(1, 150, 150, t1)], timestamp=t1)
    types2 = {event.event_type for event in events2}
    assert "person_exits_zone" in types2
