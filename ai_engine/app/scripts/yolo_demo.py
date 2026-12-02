from __future__ import annotations

import argparse
import asyncio
from time import perf_counter

import cv2

from app.config.settings import get_settings
from app.detectors.engine import InferenceService
from app.detectors.loader import ModelLoader
from app.detectors.visualization import DetectionVisualizer
from app.detectors.yolo import YOLODetector


def _parse_source(raw: str) -> str | int:
    if raw.isdigit():
        return int(raw)
    return raw


async def run_demo(source: str | int, camera_id: str) -> None:
    settings = get_settings()

    loader = ModelLoader(model_path=settings.yolo_model_path, device=settings.yolo_device)
    detector = YOLODetector(
        model_loader=loader,
        device=settings.yolo_device,
        confidence_threshold=settings.yolo_confidence,
        iou_threshold=settings.yolo_iou,
        image_size=settings.yolo_image_size,
        supported_classes=tuple(settings.supported_classes_list),
    )
    inference = InferenceService(detector=detector)
    visualizer = DetectionVisualizer()

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open camera source: {source}")

    frame_number = 0
    last_tick = perf_counter()
    local_frames = 0
    display_fps = 0.0

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError("Camera disconnected during demo stream")

            frame_number += 1
            collection = await inference.run(frame, camera_id=camera_id, frame_number=frame_number)

            local_frames += 1
            now = perf_counter()
            elapsed = now - last_tick
            if elapsed >= 1.0:
                display_fps = local_frames / elapsed
                local_frames = 0
                last_tick = now

            annotated = visualizer.draw(
                frame,
                collection,
                fps=display_fps,
                camera_name=camera_id,
            )
            cv2.imshow("SentinelAI YOLO Demo", annotated)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(description="SentinelAI YOLO person detection demo")
    parser.add_argument("--source", default="0", help="RTSP URL, camera index, or video file path")
    parser.add_argument("--camera-id", default="demo-cam")
    args = parser.parse_args()

    asyncio.run(run_demo(source=_parse_source(args.source), camera_id=args.camera_id))


if __name__ == "__main__":
    main()
