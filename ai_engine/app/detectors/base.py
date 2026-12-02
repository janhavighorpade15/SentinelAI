from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(slots=True)
class DetectionResult:
    class_name: str
    confidence: float
    bounding_box: tuple[float, float, float, float]
    center_point: tuple[float, float]
    timestamp: datetime
    camera_id: str
    frame_number: int
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return self.class_name

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        return self.bounding_box


@dataclass(slots=True)
class DetectionCollection:
    camera_id: str
    frame_number: int
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    detections: list[DetectionResult] = field(default_factory=list)
    inference_time_ms: float = 0.0
    fps: float = 0.0


class Detector(ABC):
    @abstractmethod
    async def detect(self, frame: Any, camera_id: str = "", frame_number: int = 0) -> DetectionCollection:
        raise NotImplementedError
