from app.config.settings import Settings
from app.tracking.factory import TrackerFactory


def test_tracker_factory_initializes_bytetracker() -> None:
    settings = Settings(tracker_type="bytetrack")
    tracker = TrackerFactory.create(camera_id="cam-1", settings=settings)
    assert tracker is not None
    metrics = tracker.get_metrics()
    assert metrics.active_tracks == 0
    assert metrics.tracks_created == 0
