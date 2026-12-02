from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(slots=True)
class FramePacket:
    camera_id: str
    frame_id: int
    frame: Any
    captured_at: datetime = field(default_factory=lambda: datetime.now(UTC))
