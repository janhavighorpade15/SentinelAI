from __future__ import annotations

import argparse
import time

import cv2


def _parse_source(raw: str) -> str | int:
    if raw.isdigit():
        return int(raw)
    return raw


def run_demo(source: str | int, width: int | None, height: int | None) -> None:
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open camera source: {source}")

    if width:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
    if height:
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))

    frame_count = 0
    last_tick = time.perf_counter()
    fps = 0.0

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break

            frame_count += 1
            now = time.perf_counter()
            elapsed = now - last_tick
            if elapsed >= 1.0:
                fps = frame_count / elapsed
                frame_count = 0
                last_tick = now

            cv2.putText(
                frame,
                f"FPS: {fps:.2f}",
                (16, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )
            cv2.imshow("SentinelAI Camera Demo", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(description="SentinelAI RTSP camera demo")
    parser.add_argument("--source", default="0", help="RTSP URL, camera index, or video file path")
    parser.add_argument("--width", type=int, default=None)
    parser.add_argument("--height", type=int, default=None)
    args = parser.parse_args()

    run_demo(source=_parse_source(args.source), width=args.width, height=args.height)


if __name__ == "__main__":
    main()
