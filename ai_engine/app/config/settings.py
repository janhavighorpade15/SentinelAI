from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
        validate_by_name=True,
    )

    ai_engine_name: str = Field(default="ai_engine", alias="AI_ENGINE_NAME")
    ai_engine_env: str = Field(default="development", alias="AI_ENGINE_ENV")
    health_api_host: str = Field(default="0.0.0.0", alias="HEALTH_API_HOST")
    health_api_port: int = Field(default=8088, alias="HEALTH_API_PORT")

    backend_url: str = Field(default="http://localhost:8000", alias="BACKEND_URL")
    backend_api_key: str = Field(default="replace_me", alias="BACKEND_API_KEY")
    backend_bearer_token: str = Field(default="", alias="BACKEND_BEARER_TOKEN")
    request_timeout: float = Field(default=10.0, alias="REQUEST_TIMEOUT")
    max_retries: int = Field(default=3, alias="MAX_RETRIES")
    retry_delay: float = Field(default=0.5, alias="RETRY_DELAY")
    heartbeat_interval_seconds: int = Field(default=30, alias="HEARTBEAT_INTERVAL_SECONDS")
    backend_queue_size: int = Field(default=2000, alias="BACKEND_QUEUE_SIZE")
    backend_timeout_seconds: float = Field(default=10.0, alias="BACKEND_TIMEOUT_SECONDS")
    backend_max_retries: int = Field(default=3, alias="BACKEND_MAX_RETRIES")
    backend_backoff_base: float = Field(default=0.5, alias="BACKEND_BACKOFF_BASE")

    yolo_model_path: str = Field(default="yolov8n.pt", alias="YOLO_MODEL_PATH")
    yolo_device: str = Field(default="auto", alias="YOLO_DEVICE")
    yolo_confidence: float = Field(default=0.45, alias="YOLO_CONFIDENCE")
    yolo_iou: float = Field(default=0.50, alias="YOLO_IOU")
    yolo_image_size: int = Field(default=640, alias="YOLO_IMAGE_SIZE")
    supported_classes: str = Field(default="person", alias="SUPPORTED_CLASSES")
    tracker_type: str = Field(default="bytetrack", alias="TRACKER_TYPE")
    track_max_age: int = Field(default=30, alias="TRACK_MAX_AGE")
    track_min_hits: int = Field(default=3, alias="TRACK_MIN_HITS")
    track_iou_threshold: float = Field(default=0.3, alias="TRACK_IOU_THRESHOLD")
    track_buffer: int = Field(default=50, alias="TRACK_BUFFER")
    confidence_threshold: float = Field(default=0.45, alias="CONFIDENCE_THRESHOLD")
    iou_threshold: float = Field(default=0.50, alias="IOU_THRESHOLD")
    gpu_enabled: bool = Field(default=False, alias="GPU_ENABLED")

    max_fps: int = Field(default=10, alias="MAX_FPS")
    max_capture_fps: int = Field(default=30, alias="MAX_CAPTURE_FPS")
    display_fps: int = Field(default=30, alias="DISPLAY_FPS")
    camera_timeout_seconds: int = Field(default=10, alias="CAMERA_TIMEOUT_SECONDS")
    reconnect_delay_seconds: int = Field(default=5, alias="RECONNECT_DELAY_SECONDS")
    frame_queue_size: int = Field(default=5, alias="FRAME_QUEUE_SIZE")
    process_every_n_frame: int = Field(default=1, alias="PROCESS_EVERY_N_FRAME")
    enable_frame_skip: bool = Field(default=True, alias="ENABLE_FRAME_SKIP")
    enable_async_display: bool = Field(default=False, alias="ENABLE_ASYNC_DISPLAY")
    enable_multi_thread_capture: bool = Field(default=True, alias="ENABLE_MULTI_THREAD_CAPTURE")
    frame_skip: int = Field(default=2, alias="FRAME_SKIP")
    cameras_config_file: str = Field(default="app/storage_data/cameras.json", alias="CAMERAS_CONFIG_FILE")
    reconnect_max_delay_seconds: int = Field(default=60, alias="RECONNECT_MAX_DELAY_SECONDS")
    reconnect_backoff_factor: float = Field(default=2.0, alias="RECONNECT_BACKOFF_FACTOR")

    snapshot_folder: str = Field(default="app/storage_data/snapshots", alias="SNAPSHOT_FOLDER")
    video_folder: str = Field(default="app/storage_data/videos", alias="VIDEO_FOLDER")
    zones_file: str = Field(default="app/storage_data/zones.json", alias="ZONES_FILE")

    enable_event_evidence: bool = Field(default=True, alias="ENABLE_EVENT_EVIDENCE")
    snapshot_quality: int = Field(default=85, alias="SNAPSHOT_QUALITY")
    video_duration_seconds: int = Field(default=10, alias="VIDEO_DURATION_SECONDS")
    pre_event_buffer_seconds: int = Field(default=5, alias="PRE_EVENT_BUFFER_SECONDS")
    post_event_buffer_seconds: int = Field(default=5, alias="POST_EVENT_BUFFER_SECONDS")
    evidence_retention_days: int = Field(default=30, alias="EVIDENCE_RETENTION_DAYS")
    evidence_storage_path: str = Field(default="storage", alias="EVIDENCE_STORAGE_PATH")
    enable_video_recording: bool = Field(default=True, alias="ENABLE_VIDEO_RECORDING")
    enable_snapshot_capture: bool = Field(default=True, alias="ENABLE_SNAPSHOT_CAPTURE")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def snapshot_path(self) -> Path:
        return Path(self.snapshot_folder)

    @property
    def video_path(self) -> Path:
        return Path(self.video_folder)

    @property
    def zones_path(self) -> Path:
        return Path(self.zones_file)

    @property
    def cameras_config_path(self) -> Path:
        return Path(self.cameras_config_file)

    @property
    def supported_classes_list(self) -> list[str]:
        return [item.strip().lower() for item in self.supported_classes.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
