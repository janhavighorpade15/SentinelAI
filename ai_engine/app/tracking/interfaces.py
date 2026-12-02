from __future__ import annotations

from abc import ABC, abstractmethod

from app.detectors.base import DetectionCollection
from app.tracking.models import TrackedDetection, TrackingMetrics


class TrackerInterface(ABC):
    @abstractmethod
    async def update(self, collection: DetectionCollection) -> list[TrackedDetection]:
        raise NotImplementedError

    @abstractmethod
    def get_metrics(self) -> TrackingMetrics:
        raise NotImplementedError

    @abstractmethod
    def reset(self) -> None:
        raise NotImplementedError
