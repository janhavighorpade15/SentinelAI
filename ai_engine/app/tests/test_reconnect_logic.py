from app.camera.reconnect import CameraReconnectManager


def test_exponential_backoff_and_cap() -> None:
    manager = CameraReconnectManager(delay_seconds=1.0, max_delay_seconds=5.0, backoff_factor=2.0)

    assert manager.next_delay(0) == 1.0
    assert manager.next_delay(1) == 2.0
    assert manager.next_delay(2) == 4.0
    assert manager.next_delay(3) == 5.0
