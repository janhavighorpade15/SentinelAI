"""System log repository."""

from __future__ import annotations

from app.models.system_log import SystemLog
from app.repositories.base import AsyncRepository


class SystemLogRepository(AsyncRepository[SystemLog]):
    def __init__(self) -> None:
        super().__init__(SystemLog)