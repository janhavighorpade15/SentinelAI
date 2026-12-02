from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from app.detectors.base import DetectionCollection, DetectionResult, Detector
from app.detectors.loader import ModelLoader
from app.logging.logger import get_logger

logger = get_logger("detectors.yolo")


class YOLODetector(Detector):
    def __init__(
        self,
        model_loader: ModelLoader,
        device: str,
        confidence_threshold: float,
        iou_threshold: float,
        image_size: int,
        supported_classes: tuple[str, ...] = ("person",),
    ) -> None:
        self.model_loader = model_loader
        self.device = ModelLoader.resolve_device(device)
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold
        self.image_size = image_size
        self.supported_classes = {name.lower() for name in supported_classes}
        self._model = None
        self._attempted_cuda_fallback = False

    def _ensure_model(self):
        if self._model is None:
            self._model = self.model_loader.load()
        return self._model

    def _preprocess(self, frame: Any) -> Any:
        return frame

    def _run_predict(self, frame: Any):
        model = self._ensure_model()
        return model.predict(
            source=frame,
            conf=float(self.confidence_threshold),
            iou=float(self.iou_threshold),
            imgsz=int(self.image_size),
            device=self.device,
            verbose=False,
        )

    @staticmethod
    def _to_float(value: Any) -> float:
        if hasattr(value, "item"):
            return float(value.item())
        return float(value)

    @staticmethod
    def _to_int(value: Any) -> int:
        if hasattr(value, "item"):
            return int(value.item())
        return int(value)

    def _postprocess(
        self,
        raw_results: Any,
        *,
        camera_id: str,
        frame_number: int,
        timestamp: datetime,
    ) -> list[DetectionResult]:
        if not raw_results:
            return []

        result = raw_results[0]
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            return []

        names = getattr(result, "names", {}) or {}
        detections: list[DetectionResult] = []

        for box in boxes:
            cls_index = self._to_int(box.cls[0])
            class_name = str(names.get(cls_index, cls_index)).lower()
            if class_name not in self.supported_classes:
                continue

            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = self._to_float(box.conf[0])
            center_point = ((x1 + x2) / 2.0, (y1 + y2) / 2.0)

            detections.append(
                DetectionResult(
                    class_name=class_name,
                    confidence=conf,
                    bounding_box=(float(x1), float(y1), float(x2), float(y2)),
                    center_point=(float(center_point[0]), float(center_point[1])),
                    timestamp=timestamp,
                    camera_id=camera_id,
                    frame_number=frame_number,
                )
            )
        return detections

    async def detect(self, frame: Any, camera_id: str = "", frame_number: int = 0) -> DetectionCollection:
        timestamp = datetime.now(UTC)
        start = perf_counter()
        prepared = self._preprocess(frame)

        try:
            raw_results = await asyncio.to_thread(self._run_predict, prepared)
        except Exception as exc:  # noqa: BLE001
            if (
                self.device.startswith("cuda")
                and not self._attempted_cuda_fallback
                and "cuda" in str(exc).lower()
            ):
                self._attempted_cuda_fallback = True
                self.device = "cpu"
                logger.warning("yolo_cuda_unavailable_fallback", extra={"error": str(exc)})
                try:
                    raw_results = await asyncio.to_thread(self._run_predict, prepared)
                except Exception as retry_exc:  # noqa: BLE001
                    logger.error("yolo_inference_failed", extra={"error": str(retry_exc)})
                    elapsed_ms = (perf_counter() - start) * 1000.0
                    return DetectionCollection(
                        camera_id=camera_id,
                        frame_number=frame_number,
                        timestamp=timestamp,
                        detections=[],
                        inference_time_ms=round(elapsed_ms, 2),
                        fps=round(1000.0 / elapsed_ms, 2) if elapsed_ms > 0 else 0.0,
                    )
            else:
                logger.error("yolo_inference_failed", extra={"error": str(exc)})
                elapsed_ms = (perf_counter() - start) * 1000.0
                return DetectionCollection(
                    camera_id=camera_id,
                    frame_number=frame_number,
                    timestamp=timestamp,
                    detections=[],
                    inference_time_ms=round(elapsed_ms, 2),
                    fps=round(1000.0 / elapsed_ms, 2) if elapsed_ms > 0 else 0.0,
                )

        detections = self._postprocess(
            raw_results,
            camera_id=camera_id,
            frame_number=frame_number,
            timestamp=timestamp,
        )
        elapsed_ms = (perf_counter() - start) * 1000.0
        return DetectionCollection(
            camera_id=camera_id,
            frame_number=frame_number,
            timestamp=timestamp,
            detections=detections,
            inference_time_ms=round(elapsed_ms, 2),
            fps=round(1000.0 / elapsed_ms, 2) if elapsed_ms > 0 else 0.0,
        )
