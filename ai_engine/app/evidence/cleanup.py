from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.logging.logger import get_logger

logger = get_logger("evidence.cleanup")


class EvidenceCleanupService:
    def __init__(self, retention_days: int) -> None:
        self.retention_days = max(1, int(retention_days))

    def run(self, paths: list[Path]) -> int:
        logger.info("cleanup_started", extra={"retention_days": self.retention_days})
        cutoff = datetime.now(UTC) - timedelta(days=self.retention_days)
        deleted = 0

        for root in paths:
            if not root.exists():
                continue
            for file_path in root.rglob("*"):
                if not file_path.is_file():
                    continue
                try:
                    modified = datetime.fromtimestamp(file_path.stat().st_mtime, tz=UTC)
                    if modified < cutoff:
                        file_path.unlink(missing_ok=True)
                        deleted += 1
                except Exception:
                    continue

        logger.info("cleanup_finished", extra={"deleted_files": deleted})
        return deleted
