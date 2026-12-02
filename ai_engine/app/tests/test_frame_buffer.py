from datetime import UTC, datetime

from app.camera.frame_buffer import FrameBuffer


def test_frame_buffer_latest_and_drop_count() -> None:
    buffer = FrameBuffer(max_size=2)

    buffer.push(frame_id=1, frame={"value": 1}, timestamp=datetime.now(UTC))
    buffer.push(frame_id=2, frame={"value": 2}, timestamp=datetime.now(UTC))
    buffer.push(frame_id=3, frame={"value": 3}, timestamp=datetime.now(UTC))

    latest = buffer.latest()
    assert latest is not None
    assert latest.frame_id == 3
    assert buffer.dropped_frames() == 1
