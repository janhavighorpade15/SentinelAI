from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from app.evidence.models import EvidenceRecord
from app.evidence.serializer import EvidenceSerializer
from app.evidence.storage import EvidenceStorage


def test_storage_creates_directories_and_generates_filenames(tmp_path: Path) -> None:
    storage = EvidenceStorage(tmp_path)
    storage.ensure_directories()

    assert storage.snapshot_dir.exists()
    assert storage.video_dir.exists()
    assert storage.logs_dir.exists()

    ts = datetime(2026, 7, 13, 10, 45, 32, tzinfo=UTC)
    assert storage.snapshot_filename("camera01", ts) == "camera01_20260713_104532.jpg"
    assert storage.video_filename("camera01", ts) == "camera01_20260713_104532.mp4"


def test_serializer_uses_relative_paths(tmp_path: Path) -> None:
    storage = EvidenceStorage(tmp_path)
    serializer = EvidenceSerializer(storage)
    storage.ensure_directories()

    snapshot = storage.snapshot_path_for("cam-1")
    video = storage.video_path_for("cam-1")

    record = EvidenceRecord(
        event_id="evt-1",
        camera_id="cam-1",
        track_id=12,
        rule_name="person_enters_zone",
        zone_name="z1",
        timestamp=datetime.now(UTC),
        snapshot_path=snapshot,
        video_path=video,
        confidence=0.91,
        event_type="person_enters_zone",
        severity="high",
        processing_time_ms=12.7,
    )

    payload = serializer.to_backend_payload(record)
    assert payload["snapshot_path"] is not None
    assert payload["video_path"] is not None
    assert str(payload["snapshot_path"]).startswith("evidence/snapshots/")
    assert str(payload["video_path"]).startswith("evidence/videos/")
