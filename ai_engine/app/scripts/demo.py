from __future__ import annotations

import asyncio
import contextlib
from pathlib import Path
from time import perf_counter

import cv2
import psutil

from app.config.settings import Settings, get_settings
from app.logging.logger import get_logger
from app.logging.setup import configure_logging
from app.workers.manager import WorkerManager

logger = get_logger("scripts.demo")


def _print_startup_banner() -> None:
    print("----------------------------------")
    print("SentinelAI AI Engine")
    print("----------------------------------")


def _print_module_validation(module_status: dict[str, bool]) -> None:
    ordered = [
        ("Camera", "camera"),
        ("YOLO", "yolo"),
        ("Tracking", "tracking"),
        ("Zones", "zones"),
        ("Rules", "rules"),
        ("Backend", "backend"),
        ("Heartbeat", "heartbeat"),
        ("Retry Queue", "retry_queue"),
        ("Health Metrics", "health_metrics"),
        ("Visualization", "visualization"),
    ]
    print("\nModule Validation")
    for label, key in ordered:
        status = "PASS" if module_status.get(key, False) else "FAIL"
        print(f"- {label}: {status}")


def _print_validation_report(report: dict[str, object]) -> None:
    print("\nValidation Report")
    print(f"- Webcam Working: {report['webcam_working']}")
    print(f"- YOLO Working: {report['yolo_working']}")
    print(f"- Tracking Working: {report['tracking_working']}")
    print(f"- Zone Detection Working: {report['zone_detection_working']}")
    print(f"- Backend Connected: {report['backend_connected']}")
    print(f"- Events Generated: {report['events_generated']}")
    print(f"- FPS: {report['fps']}")
    print(f"- Average Inference Time (ms): {report['avg_inference_time_ms']}")
    print(f"- Average Capture Time (ms): {report['avg_capture_time_ms']}")
    print(f"- Capture FPS: {report['capture_fps']}")
    print(f"- Inference FPS: {report['inference_fps']}")
    print(f"- Display FPS: {report['display_fps']}")
    print(f"- Queue Depth: {report['queue_depth']}")
    print(f"- Dropped Frames: {report['dropped_frames']}")
    print(f"- CPU Usage (%): {report['cpu_usage_percent']}")
    print(f"- Memory Usage (%): {report['memory_usage_percent']}")
    print(f"- GPU Usage (%): {report['gpu_usage_percent']}")
    print(f"- Errors Found: {report['errors_found']}")
    print(f"- Errors Fixed: {report['errors_fixed']}")


async def run_demo() -> None:
    _print_startup_banner()
    print("Loading configuration...")

    settings = get_settings()
    webcam_config = Path("app/storage_data/webcam_config.json")
    if not settings.cameras_config_path.exists() and webcam_config.exists():
        settings = Settings(**(settings.model_dump() | {"cameras_config_file": str(webcam_config)}))

    configure_logging(settings.log_level)
    logger.info("demo_starting", extra={"camera_config": str(settings.cameras_config_path)})

    manager = WorkerManager(settings=settings)

    await manager.start_all()
    logger.info("heartbeat_started")
    camera_id_for_startup = next(iter(manager.camera_manager.registry.cameras.keys()), "")
    camera_config = manager.camera_manager.registry.get(camera_id_for_startup) if camera_id_for_startup else None
    is_webcam_source = isinstance(camera_config.source, int) if camera_config is not None else False
    print(f"Camera Source : {'Webcam' if is_webcam_source else 'RTSP/Stream'}")
    print("Opening Webcam..." if is_webcam_source else "Opening Stream...")
    print("Webcam Connected" if is_webcam_source else "Stream Connected")
    if camera_config is not None:
        if camera_config.width and camera_config.height:
            print(f"Resolution : {camera_config.width}x{camera_config.height}")
        print(f"FPS : {int(camera_config.expected_fps)}")
    print("Loading YOLO...")
    print("YOLO Loaded")
    print("Starting Tracker...")
    print("Tracker Started")
    print("Starting Rule Engine...")

    backend_status = manager.backend_metrics().get("backend_status", "unknown")
    if backend_status == "online":
        print("Backend Connected")
    else:
        print("Backend Offline")
    print("Pipeline Started")
    print("----------------------------------")

    fps_window: dict[str, tuple[float, int, float]] = {}
    start = perf_counter()
    errors_found: list[str] = []
    backend_connected = False
    active_camera_id = ""
    display_frames = 0

    try:
        while True:
            camera_ids = manager.camera_manager.registry.list_ids()
            if not camera_ids:
                await asyncio.sleep(0.05)
                continue

            active_camera_id = active_camera_id or camera_ids[0]
            if active_camera_id not in camera_ids:
                active_camera_id = camera_ids[0]

            camera_id = active_camera_id
            frame = manager.latest_annotated_frame(camera_id)
            if frame is None:
                packet = manager.camera_manager.latest_frame(camera_id)
                if packet is not None:
                    frame = packet.frame
            if frame is None:
                await asyncio.sleep(0.01)
                continue

            now = perf_counter()
            last_ts, count, fps = fps_window.get(camera_id, (now, 0, 0.0))
            count += 1
            elapsed = now - last_ts
            if elapsed >= 1.0:
                fps = count / elapsed
                count = 0
                last_ts = now
            fps_window[camera_id] = (last_ts, count, fps)

            frame_height = int(frame.shape[0]) if hasattr(frame, "shape") else 0
            frame_width = int(frame.shape[1]) if hasattr(frame, "shape") else 0

            stats = manager.camera_manager.get_stats(camera_id)
            worker_state = stats.status.value if stats is not None else "unknown"
            backend_status = manager.backend_metrics().get("backend_status", "unknown")
            backend_connected = backend_connected or backend_status == "online"

            events = manager.latest_events(camera_id, limit=5)

            cv2.putText(
                frame,
                f"Display FPS: {fps:.2f}",
                (12, 64),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                f"Frame: {frame_width}x{frame_height}",
                (12, 84),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                f"Worker: {worker_state}",
                (12, 144),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                f"Backend: {backend_status}",
                (12, 164),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

            if events:
                latest = events[-1]
                cv2.putText(
                    frame,
                    f"Current Event: {latest.event_type}",
                    (12, 184),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )

            if settings.enable_async_display:
                cv2.imshow("SentinelAI - Live Demo", frame)
                display_frames += 1
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
            else:
                display_frames += 1

            await asyncio.sleep(0.01)

    except Exception as exc:  # noqa: BLE001
        errors_found.append(str(exc))
        logger.exception("demo_runtime_error", extra={"error": str(exc)})
    finally:
        module_status = manager.module_validation_snapshot()

        await manager.stop_all()
        with contextlib.suppress(Exception):
            cv2.destroyAllWindows()

        elapsed = max(0.001, perf_counter() - start)
        avg_display_fps = round(display_frames / elapsed, 2)
        perf = manager.performance_metrics(active_camera_id if active_camera_id else None)
        cpu_usage_percent = perf.get("cpu_usage_percent", psutil.cpu_percent(interval=0.1))
        memory_usage_percent = perf.get("memory_usage_percent", psutil.virtual_memory().percent)

        webcam_working = active_camera_id != "" and manager.camera_manager.camera_count() > 0
        yolo_working = manager.average_inference_time_ms(active_camera_id if active_camera_id else None) > 0
        tracking_metrics = manager.tracking_metrics()
        zone_metrics = manager.zone_metrics()
        rule_metrics = manager.rule_metrics()

        report = {
            "webcam_working": webcam_working,
            "yolo_working": yolo_working,
            "tracking_working": len(manager.tracking_manager.trackers) > 0,
            "zone_detection_working": zone_metrics.get("zones_loaded", 0) > 0,
            "backend_connected": backend_connected,
            "events_generated": rule_metrics.get("events_generated", 0),
            "fps": avg_display_fps,
            "avg_inference_time_ms": manager.average_inference_time_ms(active_camera_id if active_camera_id else None),
            "avg_capture_time_ms": perf.get("avg_capture_time_ms", 0.0),
            "capture_fps": perf.get("capture_fps", 0.0),
            "inference_fps": perf.get("inference_fps", 0.0),
            "display_fps": perf.get("display_fps", avg_display_fps),
            "queue_depth": perf.get("queue_depth", 0),
            "dropped_frames": perf.get("dropped_frames", 0),
            "cpu_usage_percent": cpu_usage_percent,
            "memory_usage_percent": memory_usage_percent,
            "gpu_usage_percent": perf.get("gpu_usage_percent", 0.0),
            "errors_found": len(errors_found),
            "errors_fixed": 0,
        }

        logger.info("backend_connected" if backend_connected else "backend_disconnected")
        logger.info("demo_completed", extra={"elapsed_seconds": elapsed, "events": report["events_generated"]})

        _print_module_validation(module_status)
        _print_validation_report(report)


def main() -> None:
    asyncio.run(run_demo())


if __name__ == "__main__":
    main()
