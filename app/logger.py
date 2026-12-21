"""JSON logging setup.

Every log line is one JSON object on stdout. Docker keeps stdout as the
container log, Grafana Alloy reads it from Docker and pushes it to Loki.
Because the lines are JSON, Loki can filter on fields like "level".
"""
import json
import logging
import os
import sys
from datetime import datetime, timezone

STUDENT_NAME = os.getenv("STUDENT_NAME", "Daoud Izzeldeen Daoud Jab")
STUDENT_ID = os.getenv("STUDENT_ID", "20232022205")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "service": "todo-api",
            "student_id": STUDENT_ID,
        }
        # extra={"...": ...} fields passed to the logger end up on the record
        extra = getattr(record, "extra_fields", None)
        if extra:
            entry.update(extra)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def get_logger(name: str = "todo-api") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
        logger.propagate = False
    return logger


def log(logger: logging.Logger, level: int, message: str, **fields) -> None:
    """Small helper so we can write log(logger, logging.INFO, "msg", todo_id=1)."""
    logger.log(level, message, extra={"extra_fields": fields})
