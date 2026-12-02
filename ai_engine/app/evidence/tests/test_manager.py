from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

from app.config.settings import Settings
from app.evidence.manager import EvidenceManager
from app.evidence.manager import _EvidenceTaskItem
from app.rules.models import RuleEvent


class _BackendStub:
    def __init__(self) -> None:
        self.snapshot_payloads: list[dict[str, object]] = []
        self.video_payloads: list[dict[str, object]] = []

    async def send_snapshot_metadata(self, payload: dict[str, object]) -> bool:
        self.snapshot_payloads.append(payload)
        return True

    async def send_video_clip_metadata(self, payload: dict[str, object]) -> bool:
        self.video_payloads.append(payload)
        return True


@pytest.mark.asyncio
async def test_manager_processes_multiple_events_without_blocking(tmp_path: Path) -> None:
    backend = _BackendStub()
    settings = Settings(
        evidence_storage_path=str(tmp_path),
        enable_event_evidence=True,
        enable_video_recording=False,
        enable_snapshot_capture=True,
        post_event_buffer_seconds=0,
    )
    manager = EvidenceManager(settings=settings, backend_service=backend)  # type: ignore[arg-type]

    frame = np.zeros((100, 140, 3), dtype=np.uint8)
    manager.ingest_frame("cam-1", frame, datetime.now(UTC))

    events = [
        RuleEvent(event_type="person_enters_zone", camera_id="cam-1", track_id=idx, zone_id="z1", severity="high")
        for idx in range(3)
    ]

    await manager.start()
    manager.enqueue_events(events, frame)
    await asyncio.sleep(0.25)
    await manager.stop()

    assert len(backend.snapshot_payloads) >= 3
    assert manager.metrics.saved_count >= 3
    assert manager.average_save_latency_ms() >= 0


@pytest.mark.asyncio
async def test_manager_per_camera_isolation(tmp_path: Path) -> None:
    backend = _BackendStub()
    settings = Settings(
        evidence_storage_path=str(tmp_path),
        enable_event_evidence=True,
        enable_video_recording=False,
        enable_snapshot_capture=True,
    )
    manager = EvidenceManager(settings=settings, backend_service=backend)  # type: ignore[arg-type]

    frame = np.zeros((64, 64, 3), dtype=np.uint8)
    manager.ingest_frame("cam-a", frame, datetime.now(UTC))
    manager.ingest_frame("cam-b", frame, datetime.now(UTC) + timedelta(milliseconds=50))

    assert "cam-a" in manager.buffers_by_camera
    assert "cam-b" in manager.buffers_by_camera
    assert manager.buffers_by_camera["cam-a"].size() == 1
    assert manager.buffers_by_camera["cam-b"].size() == 1


@pytest.mark.asyncio
async def test_manager_video_creation_and_metadata(tmp_path: Path) -> None:
    backend = _BackendStub()
    settings = Settings(
        evidence_storage_path=str(tmp_path),
        enable_event_evidence=True,
        enable_video_recording=True,
        enable_snapshot_capture=True,
        pre_event_buffer_seconds=1,
        post_event_buffer_seconds=0,
        video_duration_seconds=2,
        display_fps=10,
    )
    manager = EvidenceManager(settings=settings, backend_service=backend)  # type: ignore[arg-type]

    ts = datetime.now(UTC)
    for offset in range(8):
        frame = np.zeros((72, 96, 3), dtype=np.uint8)
        manager.ingest_frame("cam-1", frame, ts + timedelta(milliseconds=100 * offset))

    event = RuleEvent(
        event_type="person_enters_zone",
        camera_id="cam-1",
        track_id=7,
        zone_id="restricted-a",
        timestamp=ts + timedelta(milliseconds=500),
        severity="high",
    )
    item = _EvidenceTaskItem(event=event, frame=np.zeros((72, 96, 3), dtype=np.uint8))

    await manager._process_event(item)

    assert backend.snapshot_payloads
    assert backend.video_payloads
    payload = backend.video_payloads[-1]
    assert payload.get("snapshot_path") is not None
    assert payload.get("video_path") is not None


def test_memory_impact_reporting(tmp_path: Path) -> None:
    backend = _BackendStub()
    settings = Settings(evidence_storage_path=str(tmp_path), enable_event_evidence=True)
    manager = EvidenceManager(settings=settings, backend_service=backend)  # type: ignore[arg-type]

    manager.ingest_frame("cam-1", np.zeros((32, 32, 3), dtype=np.uint8), datetime.now(UTC))
    assert manager.memory_impact_mb() >= 0
