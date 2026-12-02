from __future__ import annotations

from app.config.settings import Settings


def ensure_storage_paths(settings: Settings) -> None:
    settings.snapshot_path.mkdir(parents=True, exist_ok=True)
    settings.video_path.mkdir(parents=True, exist_ok=True)
    settings.cameras_config_path.parent.mkdir(parents=True, exist_ok=True)
