from app.utils.rtsp import is_valid_rtsp_url


def test_valid_rtsp_url() -> None:
    assert is_valid_rtsp_url("rtsp://camera.local/stream") is True


def test_invalid_rtsp_url() -> None:
    assert is_valid_rtsp_url("https://example.com/video") is False