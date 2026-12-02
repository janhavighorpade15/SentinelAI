from __future__ import annotations

from datetime import UTC, datetime

from app.rules.models import RuleEvent


def test_rule_event_fields() -> None:
    ts = datetime.now(UTC)
    event = RuleEvent(
        event_type="person_enters_zone",
        camera_id="cam-1",
        track_id=7,
        zone_id="z1",
        timestamp=ts,
        duration=0.0,
        confidence=0.95,
        severity="medium",
        metadata={"source": "unit-test"},
    )

    assert str(event.event_id)
    assert event.event_type == "person_enters_zone"
    assert event.camera_id == "cam-1"
    assert event.track_id == 7
    assert event.zone_id == "z1"
    assert event.timestamp == ts
    assert event.severity == "medium"
