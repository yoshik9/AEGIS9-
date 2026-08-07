"""
AEGIS Logging
-------------
Configures structured logging for the application.

- In development (log_json=False): colourised, human-readable output via
  the standard `logging` module.
- In staging/production (log_json=True): newline-delimited JSON that can
  be shipped to Loki, ELK, or any log aggregator.

Usage
-----
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    logger.info("Server started", extra={"port": 8000})
"""

import logging
import sys
from typing import Any

try:
    import structlog  # optional: install for richer structured output
    _has_structlog = True
except ImportError:
    _has_structlog = False


def setup_logging(log_level: str = "INFO", json_logs: bool = False) -> None:
    """Call once at application startup to configure the root logger."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    if json_logs:
        _configure_json_logging(numeric_level)
    else:
        _configure_text_logging(numeric_level)

    # Silence noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def _configure_text_logging(level: int) -> None:
    """Human-readable colourised format for local development."""
    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_fmt = "%H:%M:%S"
    logging.basicConfig(
        level=level,
        format=fmt,
        datefmt=date_fmt,
        stream=sys.stdout,
    )


def _configure_json_logging(level: int) -> None:
    """
    Machine-readable JSON format for staging / production.
    Each log line is a JSON object with timestamp, level, logger, and message.
    """
    import json
    import traceback

    class _JsonFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:  # type: ignore[override]
            payload: dict[str, Any] = {
                "timestamp": self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S"),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
            if record.exc_info:
                payload["exception"] = traceback.format_exception(*record.exc_info)
            # Merge any extra fields the caller passed via `extra={...}`
            for key, value in record.__dict__.items():
                if key not in logging.LogRecord.__dict__ and key not in payload:
                    payload[key] = value
            return json.dumps(payload, default=str)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_JsonFormatter())
    root = logging.getLogger()
    root.setLevel(level)
    root.handlers = [handler]


def get_logger(name: str) -> logging.Logger:
    """Return a module-level logger. Always prefer this over `logging.getLogger`."""
    return logging.getLogger(name)
