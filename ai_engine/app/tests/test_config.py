from app.config.settings import Settings


def test_settings_defaults() -> None:
    settings = Settings()
    assert settings.backend_url.startswith("http")
    assert settings.frame_queue_size > 0
    assert settings.max_fps > 0
    assert settings.enable_event_evidence is True
    assert settings.snapshot_quality > 0
    assert settings.evidence_retention_days > 0


def test_yolo_settings_parse_supported_classes() -> None:
    settings = Settings(
        yolo_device="auto",
        yolo_confidence=0.33,
        yolo_iou=0.55,
        yolo_image_size=960,
        supported_classes="person, bicycle , car",
    )

    assert settings.yolo_device == "auto"
    assert settings.yolo_confidence == 0.33
    assert settings.yolo_iou == 0.55
    assert settings.yolo_image_size == 960
    assert settings.supported_classes_list == ["person", "bicycle", "car"]


def test_tracker_settings_defaults_and_override() -> None:
    defaults = Settings()
    assert defaults.tracker_type == "bytetrack"
    assert defaults.track_max_age > 0
    assert defaults.track_min_hits > 0

    custom = Settings(
        tracker_type="bytetrack",
        track_max_age=20,
        track_min_hits=2,
        track_iou_threshold=0.4,
        track_buffer=80,
    )
    assert custom.track_max_age == 20
    assert custom.track_min_hits == 2
    assert custom.track_iou_threshold == 0.4
    assert custom.track_buffer == 80


def test_evidence_settings_override() -> None:
    settings = Settings(
        enable_event_evidence=True,
        snapshot_quality=92,
        video_duration_seconds=12,
        pre_event_buffer_seconds=4,
        post_event_buffer_seconds=6,
        evidence_retention_days=14,
        evidence_storage_path="storage",
        enable_video_recording=True,
        enable_snapshot_capture=True,
    )

    assert settings.snapshot_quality == 92
    assert settings.video_duration_seconds == 12
    assert settings.pre_event_buffer_seconds == 4
    assert settings.post_event_buffer_seconds == 6
    assert settings.evidence_retention_days == 14
    assert settings.evidence_storage_path == "storage"
