from __future__ import annotations

from enum import StrEnum


class WorkerStatus(StrEnum):
    STARTING = "starting"
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
