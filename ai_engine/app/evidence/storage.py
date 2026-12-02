from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


class EvidenceStorage:
    def __init__(self, root_path: Path | str) -> None:
        self.root = Path(root_path)
        self.evidence_root = self.root / "evidence"
        self.snapshot_dir = self.evidence_root / "snapshots"
        self.video_dir = self.evidence_root / "videos"
        self.logs_dir = self.evidence_root / "logs"

    def ensure_directories(self) -> None:
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.video_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_camera_name(camera_id: str) -> str:
        return camera_id.replace(" ", "_").replace("/", "_").replace("\\", "_")

    @staticmethod
    def _unique_suffix() -> str:
        return uuid4().hex[:8]

    def snapshot_filename(self, camera_id: str, ts: datetime | None = None) -> str:
        now = (ts or datetime.now(UTC)).astimezone(UTC)
        return f"{self._safe_camera_name(camera_id)}_{now:%Y%m%d_%H%M%S_%f}_{self._unique_suffix()}.jpg"

    def video_filename(self, camera_id: str, ts: datetime | None = None) -> str:
        now = (ts or datetime.now(UTC)).astimezone(UTC)
        return f"{self._safe_camera_name(camera_id)}_{now:%Y%m%d_%H%M%S_%f}_{self._unique_suffix()}.mp4"

    def snapshot_path_for(self, camera_id: str, ts: datetime | None = None) -> Path:
        return self.snapshot_dir / self.snapshot_filename(camera_id, ts)

    def video_path_for(self, camera_id: str, ts: datetime | None = None) -> Path:
        return self.video_dir / self.video_filename(camera_id, ts)

    def to_relative_path(self, path: Path | None) -> str | None:
        if path is None:
            return None
        try:
            return str(path.resolve().relative_to(self.root.resolve())).replace("\\", "/")
        except Exception:
            return str(path).replace("\\", "/")
