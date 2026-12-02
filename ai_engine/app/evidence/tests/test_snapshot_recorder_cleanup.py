from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from app.evidence.cleanup import EvidenceCleanupService
from app.evidence.models import BufferedFrame
from app.evidence.recorder import CircularFrameBuffer, VideoRecorder
from app.evidence.snapshot import SnapshotManager


def test_snapshot_creation(tmp_path: Path) -> None:
    frame = np.zeros((80, 120, 3), dtype=np.uint8)
    frame[:, :] = (10, 200, 20)

    path = tmp_path / "evidence" / "snapshots" / "camera01_20260713_104532.jpg"
    manager = SnapshotManager(jpeg_quality=90)

    ok = manager.save(frame, path)
    assert ok is True
    assert path.exists()


def test_circular_buffer_drops_oldest() -> None:
    buffer = CircularFrameBuffer(max_frames=2)
    now = datetime.now(UTC)

    for idx in range(3):
        buffer.append(
            BufferedFrame(camera_id="cam-1", timestamp=now + timedelta(seconds=idx), frame=np.zeros((4, 4, 3), dtype=np.uint8))
        )

    assert buffer.size() == 2
    frames = buffer.frames_in_range(now, now + timedelta(seconds=5))
    assert len(frames) == 2


def test_video_creation_with_fallback_codec(tmp_path: Path) -> None:
    recorder = VideoRecorder(display_fps=10)
    base = datetime.now(UTC)
    frames = [
        BufferedFrame(camera_id="cam-1", timestamp=base + timedelta(milliseconds=100 * i), frame=np.zeros((64, 64, 3), dtype=np.uint8))
        for i in range(5)
    ]

    output = tmp_path / "evidence" / "videos" / "camera01_20260713_104532.mp4"
    ok = recorder.write_clip(output, frames)

    assert ok is True
    assert output.exists()


def test_retention_cleanup(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    snap_dir = root / "snapshots"
    vid_dir = root / "videos"
    snap_dir.mkdir(parents=True, exist_ok=True)
    vid_dir.mkdir(parents=True, exist_ok=True)

    old_file = snap_dir / "old.jpg"
    new_file = vid_dir / "new.mp4"
    old_file.write_bytes(b"old")
    new_file.write_bytes(b"new")

    old_time = datetime.now(UTC) - timedelta(days=40)
    new_time = datetime.now(UTC)
    old_epoch = old_time.timestamp()
    new_epoch = new_time.timestamp()

    import os

    os.utime(old_file, (old_epoch, old_epoch))
    os.utime(new_file, (new_epoch, new_epoch))

    deleted = EvidenceCleanupService(retention_days=30).run([snap_dir, vid_dir])

    assert deleted == 1
    assert not old_file.exists()
    assert new_file.exists()
