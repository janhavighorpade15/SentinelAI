"""Structured logging configuration."""

from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from app.core.config.settings import Settings


class JsonFormatter(logging.Formatter):
    """Render log records as JSON lines."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003 - standard logging API
        payload = {
            "timestamp": self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if hasattr(record, "request_id"):
            payload["request_id"] = record.request_id
        return json.dumps(payload, default=str)


def _build_handler(path: Path, level: int, formatter: logging.Formatter, max_bytes: int, backup_count: int) -> RotatingFileHandler:
    handler = RotatingFileHandler(path, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8")
    handler.setLevel(level)
    handler.setFormatter(formatter)
    return handler


def setup_logging(settings: Settings) -> None:
    """Configure application, access, and error loggers."""

    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    json_formatter = JsonFormatter()
    text_formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(log_level)

    application_handler = _build_handler(
        settings.logs_dir / "app.log",
        log_level,
        json_formatter,
        settings.log_file_max_bytes,
        settings.log_file_backup_count,
    )
    error_handler = _build_handler(
        settings.logs_dir / "error.log",
        logging.ERROR,
        json_formatter,
        settings.log_file_max_bytes,
        settings.log_file_backup_count,
    )
    access_handler = _build_handler(
        settings.logs_dir / "access.log",
        log_level,
        text_formatter,
        settings.log_file_max_bytes,
        settings.log_file_backup_count,
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(text_formatter)

    root_logger.addHandler(application_handler)
    root_logger.addHandler(error_handler)
    root_logger.addHandler(console_handler)

    logging.getLogger("uvicorn.access").handlers = [access_handler]
    logging.getLogger("uvicorn.error").handlers = [application_handler, error_handler]


def get_logger(name: str, extra: dict[str, Any] | None = None) -> logging.LoggerAdapter:
    """Return a logger adapter with optional static context."""

    return logging.LoggerAdapter(logging.getLogger(name), extra or {})
