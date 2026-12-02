"""RTSP URL validation helpers."""

from __future__ import annotations

from urllib.parse import urlparse


def normalize_rtsp_url(url: str) -> str:
    """Return a normalized RTSP URL string."""

    return url.strip()


def is_valid_rtsp_url(url: str) -> bool:
    """Return True when a URL looks like a valid RTSP endpoint."""

    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"rtsp", "rtsps"}:
        return False
    if not parsed.hostname:
        return False
    return True


def mask_rtsp_url(url: str) -> str:
    """Mask credentials and path details for safe API responses."""

    parsed = urlparse(url)
    if not parsed.scheme or not parsed.hostname:
        return "***"

    credentials = "***:***@" if parsed.username or parsed.password else ""
    hostname = parsed.hostname
    port = f":{parsed.port}" if parsed.port else ""
    path = parsed.path if parsed.path else ""
    return f"{parsed.scheme}://{credentials}{hostname}{port}{path}"
