from __future__ import annotations

import asyncio
import contextlib
from time import perf_counter
from threading import Event, Thread

import cv2

from app.camera.frame_buffer import FrameBuffer
from app.camera.health import CameraHealthMonitor
from app.camera.models import CameraStats, CameraStreamConfig, CameraWorkerState, ProcessedFramePacket
from app.camera.processor import FrameProcessor
from app.camera.reconnect import CameraReconnectManager
from app.logging.logger import get_logger

logger = get_logger("camera.worker")


class CameraWorker:
    def __init__(
        self,
        config: CameraStreamConfig,
        reconnect_manager: CameraReconnectManager,
        health_monitor: CameraHealthMonitor,
        processor: FrameProcessor | None = None,
    ) -> None:
        self.config = config
        self.camera_id = config.camera_id
        self.reconnect_manager = reconnect_manager
        self.health_monitor = health_monitor
        self.processor = processor or FrameProcessor(width=config.width, height=config.height, color_format=config.color_format)

        self.buffer = FrameBuffer(max_size=config.buffer_size)
        self._state = CameraWorkerState.STOPPED
        self._stop_event = Event()
        self._thread: Thread | None = None
        self._frame_counter = 0
        self._capture: cv2.VideoCapture | None = None
        self._last_logged_fps = 0.0
        self._last_buffer_drop_count = 0
        self._capture_time_ms_window: list[float] = []

    async def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._state = CameraWorkerState.STARTING
        self.health_monitor.set_status(self.camera_id, CameraWorkerState.STARTING)
        logger.info("camera_worker_started", extra={"camera_id": self.camera_id, "source": self.config.source})
        self._thread = Thread(target=self._run_blocking, name=f"camera-worker-{self.camera_id}", daemon=True)
        self._thread.start()

    async def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            await asyncio.to_thread(self._thread.join, 3.0)
        self._release_capture()
        self._state = CameraWorkerState.STOPPED
        self.health_monitor.set_status(self.camera_id, CameraWorkerState.STOPPED)
        logger.info("camera_worker_stopped", extra={"camera_id": self.camera_id})

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and self._state in {
            CameraWorkerState.RUNNING,
            CameraWorkerState.RECONNECTING,
            CameraWorkerState.STARTING,
        }

    @property
    def state(self) -> CameraWorkerState:
        return self._state

    def latest_frame(self) -> ProcessedFramePacket | None:
        latest = self.buffer.latest()
        if latest is None:
            return None
        return ProcessedFramePacket(
            camera_id=self.camera_id,
            frame_id=latest.frame_id,
            frame=latest.frame,
            timestamp=latest.timestamp,
        )

    def stats(self) -> CameraStats:
        stat = self.health_monitor.ensure(self.camera_id)
        stat.dropped_frames = max(stat.dropped_frames, self.buffer.dropped_frames())
        if self._capture_time_ms_window:
            stat.avg_capture_time_ms = round(sum(self._capture_time_ms_window) / len(self._capture_time_ms_window), 2)
        return stat

    def _run_blocking(self) -> None:
        attempt = 0
        skip = max(0, self.config.frame_skip)
        target_fps = max(1.0, self.config.expected_fps)
        expected_delay = 1.0 / target_fps

        while not self._stop_event.is_set():
            capture = self._open_capture()
            if capture is None:
                self._state = CameraWorkerState.RECONNECTING
                self.health_monitor.set_status(self.camera_id, CameraWorkerState.RECONNECTING)
                self.health_monitor.record_reconnect(self.camera_id)
                attempt += 1
                delay = self.reconnect_manager.next_delay(attempt)
                logger.warning(
                    "camera_reconnect_attempt",
                    extra={"camera_id": self.camera_id, "attempt": attempt, "delay_seconds": delay},
                )
                if self._stop_event.wait(delay):
                    break
                continue

            attempt = 0
            self._capture = capture
            self._state = CameraWorkerState.RUNNING
            self.health_monitor.set_status(self.camera_id, CameraWorkerState.RUNNING)
            logger.info("camera_connected", extra={"camera_id": self.camera_id})
            logger.info("camera_reconnect_success", extra={"camera_id": self.camera_id})

            try:
                while not self._stop_event.is_set():
                    capture_started = perf_counter()
                    ok, frame = capture.read()
                    if not ok or frame is None:
                        raise RuntimeError("frame_read_failed")

                    self._frame_counter += 1
                    frame_id = self._frame_counter
                    if skip and frame_id % (skip + 1) != 0:
                        continue

                    processed = self.processor.process(self.camera_id, frame_id, frame)
                    self.buffer.push(processed.frame_id, processed.frame, processed.timestamp)

                    total_drops = self.buffer.dropped_frames()
                    if total_drops > self._last_buffer_drop_count:
                        dropped_now = total_drops - self._last_buffer_drop_count
                        self._last_buffer_drop_count = total_drops
                        self.health_monitor.record_drop(self.camera_id, dropped_now)
                        logger.warning(
                            "camera_queue_full_frame_dropped",
                            extra={"camera_id": self.camera_id, "dropped": dropped_now, "queue_size": self.buffer.size()},
                        )

                    capture_elapsed_ms = max(0.0, (perf_counter() - capture_started) * 1000.0)
                    self._capture_time_ms_window.append(capture_elapsed_ms)
                    if len(self._capture_time_ms_window) > 300:
                        self._capture_time_ms_window.pop(0)

                    stat = self.health_monitor.record_frame(self.camera_id)
                    stat.dropped_frames = max(stat.dropped_frames, self.buffer.dropped_frames())
                    stat.avg_capture_time_ms = round(sum(self._capture_time_ms_window) / len(self._capture_time_ms_window), 2)
                    if abs(stat.current_fps - self._last_logged_fps) >= 1.0:
                        logger.info(
                            "camera_fps_changed",
                            extra={"camera_id": self.camera_id, "fps": stat.current_fps},
                        )
                        self._last_logged_fps = stat.current_fps

                    if expected_delay > 0:
                        remaining = max(0.0, expected_delay - (perf_counter() - capture_started))
                        if remaining > 0:
                            self._stop_event.wait(remaining)

            except Exception as exc:  # noqa: BLE001
                self._state = CameraWorkerState.RECONNECTING
                self.health_monitor.set_status(self.camera_id, CameraWorkerState.RECONNECTING)
                self.health_monitor.mark_error(self.camera_id, str(exc))
                self.health_monitor.record_reconnect(self.camera_id)
                logger.warning("camera_disconnected", extra={"camera_id": self.camera_id, "error": str(exc)})
                delay = self.reconnect_manager.next_delay(1)
                logger.warning(
                    "camera_reconnect_attempt",
                    extra={"camera_id": self.camera_id, "attempt": 1, "delay_seconds": delay},
                )
                if self._stop_event.wait(delay):
                    break
            finally:
                self._release_capture()

        self._state = CameraWorkerState.STOPPED
        self.health_monitor.set_status(self.camera_id, CameraWorkerState.STOPPED)

    def _open_capture(self) -> cv2.VideoCapture | None:
        source = self.config.source
        backends = [None]
        if isinstance(source, int):
            logger.info("camera_source_webcam", extra={"camera_id": self.camera_id, "index": source})
            backends = [
                getattr(cv2, "CAP_DSHOW", None),
                getattr(cv2, "CAP_MSMF", None),
                None,
            ]
        else:
            timeout_ms = int(max(0.1, self.config.connect_timeout_seconds) * 1000)
            logger.info("camera_source_stream", extra={"camera_id": self.camera_id, "source": source})

        for backend in backends:
            if backend is None:
                capture = cv2.VideoCapture(source)
            else:
                capture = cv2.VideoCapture(source, backend)

            if not isinstance(source, int) and hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
                capture.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, float(timeout_ms))

            if capture.isOpened():
                break

            capture.release()
        else:
            if isinstance(source, int):
                logger.error("ERROR: Unable to open webcam.", extra={"camera_id": self.camera_id, "index": source})
            else:
                logger.error("camera_open_failed", extra={"camera_id": self.camera_id, "source": source})
            self.health_monitor.mark_error(self.camera_id, "camera_open_failed")
            return None

        if self.config.width:
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, float(self.config.width))
        if self.config.height:
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self.config.height))
        if self.config.expected_fps:
            capture.set(cv2.CAP_PROP_FPS, float(self.config.expected_fps))

        return capture

    def _release_capture(self) -> None:
        if self._capture is None:
            return
        with contextlib.suppress(Exception):
            self._capture.release()
        self._capture = None
