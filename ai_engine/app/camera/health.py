from __future__ import annotations

from dataclasses import dataclass, field
from collections import deque
from datetime import UTC, datetime

from app.camera.models import CameraStats, CameraWorkerState


@dataclass
class _FrameWindow:
    timestamps: deque[datetime] = field(default_factory=deque)

    def append(self, ts: datetime, window_seconds: float = 5.0) -> float:
        self.timestamps.append(ts)
        cutoff = ts.timestamp() - window_seconds
        while self.timestamps and self.timestamps[0].timestamp() < cutoff:
            self.timestamps.popleft()
        if len(self.timestamps) <= 1:
            return 0.0
        duration = max(0.001, self.timestamps[-1].timestamp() - self.timestamps[0].timestamp())
        return round((len(self.timestamps) - 1) / duration, 2)


@dataclass
class CameraHealthMonitor:
    stats: dict[str, CameraStats] = field(default_factory=dict)
    _windows: dict[str, _FrameWindow] = field(default_factory=dict)

    def ensure(self, camera_id: str) -> CameraStats:
        if camera_id not in self.stats:
            self.stats[camera_id] = CameraStats(camera_id=camera_id)
        if camera_id not in self._windows:
            self._windows[camera_id] = _FrameWindow()
        return self.stats[camera_id]

    def set_status(self, camera_id: str, status: CameraWorkerState) -> None:
        stat = self.ensure(camera_id)
        stat.status = status

    def record_frame(self, camera_id: str) -> CameraStats:
        stat = self.ensure(camera_id)
        now = datetime.now(UTC)
        stat.frames_received += 1
        stat.last_frame_at = now
        stat.current_fps = self._windows[camera_id].append(now)
        return stat

    def record_drop(self, camera_id: str, count: int = 1) -> CameraStats:
        stat = self.ensure(camera_id)
        stat.dropped_frames += max(0, count)
        return stat

    def record_reconnect(self, camera_id: str) -> CameraStats:
        stat = self.ensure(camera_id)
        stat.reconnect_count += 1
        return stat

    def mark_error(self, camera_id: str, error: str) -> CameraStats:
        stat = self.ensure(camera_id)
        stat.last_error = error
        return stat

    def snapshot(self) -> dict[str, CameraStats]:
        return dict(self.stats)

    def aggregate(self) -> dict[str, float | int]:
        values = list(self.stats.values())
        online = sum(1 for stat in values if stat.status == CameraWorkerState.RUNNING)
        offline = sum(1 for stat in values if stat.status in {CameraWorkerState.STOPPED, CameraWorkerState.FAILED})
        reconnecting = sum(1 for stat in values if stat.status == CameraWorkerState.RECONNECTING)

        return {
            "total_cameras": len(values),
            "online_cameras": online,
            "offline_cameras": offline,
            "reconnecting_cameras": reconnecting,
            "current_fps": round(sum(stat.current_fps for stat in values), 2),
            "reconnect_count": sum(stat.reconnect_count for stat in values),
            "dropped_frames": sum(stat.dropped_frames for stat in values),
        }
