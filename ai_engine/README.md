# AI Engine

SentinelAI camera streaming engine. This service is standalone and production-oriented for reliable multi-camera video ingestion.

## Scope

- Connect to RTSP cameras, USB cameras, and local video files.
- Stream continuously with per-camera worker isolation.
- Reconnect automatically with exponential backoff.
- Maintain camera health and frame statistics.
- Expose health and readiness metrics for operations.

This iteration intentionally focuses on streaming only.

## Streaming Architecture

- Camera orchestration: `app/camera/manager.py`
- Per-camera runtime worker: `app/camera/worker.py`
- Thread-safe buffering: `app/camera/frame_buffer.py`
- Frame normalization: `app/camera/processor.py`
- Registry and status tracking: `app/camera/registry.py`
- Health metrics and aggregation: `app/camera/health.py`
- Reconnect policy: `app/camera/reconnect.py`
- Camera config loader (`.env` + JSON): `app/camera/config_loader.py`
- Worker supervision: `app/workers/manager.py`, `app/workers/supervisor.py`

## Configuration

Configuration is loaded from `.env` and camera definitions are loaded from `CAMERAS_CONFIG_FILE`.

Example camera JSON (`app/storage_data/cameras.json`):

```json
{
   "cameras": [
      {
         "camera_id": "cam-lobby-01",
         "source": "rtsp://username:password@10.0.0.15:554/stream1",
         "enabled": true,
         "expected_fps": 12,
         "resolution": "1280x720",
         "reconnect_delay_seconds": 3,
         "frame_skip": 0,
         "buffer_size": 64,
         "connect_timeout_seconds": 10,
         "color_format": "bgr"
      }
   ]
}
```

`source` also supports:

- USB camera index (`0`, `1`, ...)
- Video file path (`./samples/test.mp4`)

## Health Endpoints

- `GET /health`
- `GET /ready`
- `GET /metrics`

Returned camera telemetry includes:

- Total, online, offline, and reconnecting cameras
- Aggregate FPS
- Reconnect count
- Dropped frame count

## Logging

Key structured events include:

- `camera_worker_started`
- `camera_connected`
- `camera_disconnected`
- `camera_reconnect_attempt`
- `camera_reconnect_success`
- `camera_fps_changed`
- `camera_worker_stopped`

## Local Run

1. Create and activate venv.
2. Install dependencies.
3. Copy `.env.example` to `.env`.
4. Provide camera config JSON at `CAMERAS_CONFIG_FILE`.
5. Run API service:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8088
```

## Demo Script

Start a single stream and display live FPS overlay in OpenCV:

```bash
python -m app.scripts.camera_demo --source "rtsp://user:pass@host:554/stream"
```

Press `q` to quit cleanly.

## Testing

Run all tests:

```bash
pytest app/tests -q
```

Included streaming-focused tests:

- Camera manager lifecycle and JSON loading
- Camera worker behavior
- Frame buffer behavior
- Reconnect backoff policy
- Health monitoring aggregation
- Worker lifecycle supervision
