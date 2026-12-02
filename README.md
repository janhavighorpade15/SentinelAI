# Sentinel AI

An AI-powered CCTV video analytics platform that ingests live camera feeds,
detects objects in real time with YOLOv8, and surfaces alerts and evidence
through a web dashboard.

## Features
- Multi-camera ingestion from RTSP streams, USB cameras, and video files
- Per-camera worker isolation with automatic reconnect and exponential backoff
- YOLOv8 object detection with ByteTrack object tracking
- Restricted zone monitoring with a rule engine for entry and exit events
- Evidence capture (snapshots and video clips) with automatic cleanup
- REST API for authentication, cameras, alerts, and events
- React dashboard for live monitoring and analytics
- Health and readiness endpoints for operations
- Dockerized services with Alembic database migrations

## Architecture
| Component | Description | Tech |
|---|---|---|
| `ai_engine/` | Camera streaming, detection, tracking, evidence recording | Python, OpenCV, YOLOv8 |
| `backend/` | REST API, authentication, alerts, events | FastAPI, SQLAlchemy, PostgreSQL, Redis, JWT |
| `dashboard/` | Monitoring UI | React, TypeScript, Vite, Tailwind CSS, Recharts |

## Getting Started
Each service has its own setup guide:
- [AI Engine](ai_engine/README.md)
- [Backend](backend/README.md)
- [Dashboard](dashboard/README.md)

Copy each `.env.example` to `.env` and fill in your values before running.
