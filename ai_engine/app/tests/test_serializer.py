from __future__ import annotations

from datetime import UTC, datetime

from app.backend_client.serializer import EventSerializer
from app.rules.models import RuleEvent


def test_event_serializer_payload() -> None:
    ts = datetime.now(UTC)
    event = RuleEvent(
        event_type="person_enters_zone",
        camera_id="cam-1",
        track_id=12,
        zone_id="zone-a",
        timestamp=ts,
        duration=1.5,
        confidence=0.91,
        severity="high",
        metadata={"k": "v"},
    )

    payload = EventSerializer().to_backend_event(event)
    assert payload["event_type"] == "person_enters_zone"
    assert payload["camera_id"] == "cam-1"
    assert payload["track_id"] == 12
    assert payload["zone_id"] == "zone-a"
    assert payload["severity"] == "high"
    assert payload["metadata"]["k"] == "v"
