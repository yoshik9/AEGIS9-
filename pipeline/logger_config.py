"""
Pipeline Logger Configuration
=============================
Provides structured logging for every stage of the AEGIS Telemetry Processing Pipeline.
Ensures telemetry records are traceable from ingestion to prediction, health score, and alert generation.
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class StructuredPipelineFormatter(logging.Formatter):
    """
    Custom log formatter emitting structured log records with stage tags and metadata.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "stage": getattr(record, "stage", "PIPELINE"),
            "telemetry_id": getattr(record, "telemetry_id", "-"),
            "record_index": getattr(record, "record_index", "-"),
            "message": record.getMessage(),
        }

        # Include additional extra kwargs if attached
        if hasattr(record, "extra_fields") and isinstance(record.extra_fields, dict):
            log_obj.update(record.extra_fields)

        return json.dumps(log_obj)


def get_pipeline_logger(
    name: str = "AEGIS_Pipeline",
    log_file: Optional[Path | str] = None,
    level: int = logging.INFO,
    json_format: bool = False,
) -> logging.Logger:
    """
    Configures and returns a logger instance dedicated to telemetry pipeline tracking.

    Args:
        name: Name of the logger.
        log_file: Path to log file destination. If None, defaults to reports/pipeline_run.log.
        level: Logging level (INFO, DEBUG, etc.).
        json_format: Whether console output should be strict JSON or readable text.

    Returns:
        logging.Logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers if re-initialized
    if logger.hasHandlers():
        return logger

    # Ensure log directory exists
    if log_file is None:
        reports_dir = Path(__file__).resolve().parents[1] / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        log_file = reports_dir / "pipeline_run.log"
    else:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)

    if json_format:
        console_handler.setFormatter(StructuredPipelineFormatter())
    else:
        readable_fmt = logging.Formatter(
            fmt="[%(asctime)s] [%(levelname)s] [%(stage)s] [%(telemetry_id)s] %(message)s",
            datefmt="%H:%M:%S",
        )
        console_handler.setFormatter(readable_fmt)

    # File Handler (Always structured JSON for auditability)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(StructuredPipelineFormatter())

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger
