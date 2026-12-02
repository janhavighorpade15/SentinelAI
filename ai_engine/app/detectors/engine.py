from __future__ import annotations

from typing import Any

from app.detectors.base import DetectionCollection, DetectionResult, Detector


class InferenceService:
    def __init__(self, detector: Detector) -> None:
        self.detector = detector

    async def run(self, frame: Any, camera_id: str = "", frame_number: int = 0) -> DetectionCollection:
        return await self.detector.detect(frame, camera_id=camera_id, frame_number=frame_number)


class InferenceEngine(InferenceService):
    async def run(self, frame: Any, camera_id: str = "", frame_number: int = 0) -> list[DetectionResult]:
        collection = await self.detector.detect(frame, camera_id=camera_id, frame_number=frame_number)
        return collection.detections
