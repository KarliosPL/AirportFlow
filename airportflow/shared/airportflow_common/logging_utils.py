"""Ustrukturyzowane logowanie JSON z maskowaniem danych wrazliwych (NFR-12, R-12)."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict

SENSITIVE_KEYS = {
    "password",
    "haslo",
    "haslo_hash",
    "password_hash",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "jwt_secret",
    "api_key",
}

EMAIL_RE = re.compile(r"([a-zA-Z0-9._%+-])[a-zA-Z0-9._%+-]*@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})")
BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def mask_email(value: str) -> str:
    return EMAIL_RE.sub(r"\1***@\2", value)


def mask_text(text: str) -> str:
    masked = BEARER_RE.sub(r"\1[REDACTED]", text)
    return mask_email(masked)


def mask_sensitive(data: Any) -> Any:
    """Rekurencyjnie maskuje wartosci wrazliwe przed zapisem do logow lub audytu."""
    if isinstance(data, dict):
        sanitized: Dict[str, Any] = {}
        for k, v in data.items():
            key_lower = str(k).lower()
            if key_lower in SENSITIVE_KEYS:
                sanitized[k] = "[REDACTED]"
            elif key_lower == "email" and isinstance(v, str):
                sanitized[k] = mask_email(v)
            else:
                sanitized[k] = mask_sensitive(v)
        return sanitized
    if isinstance(data, list):
        return [mask_sensitive(item) for item in data]
    if isinstance(data, str):
        return mask_text(data)
    return data


class JsonLogFormatter(logging.Formatter):
    def __init__(self, service_name: str) -> None:
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": self.service_name,
            "logger": record.name,
            "message": mask_text(record.getMessage()),
        }
        extra_data = getattr(record, "extra_data", None)
        if extra_data is not None:
            payload["data"] = mask_sensitive(extra_data)
        if record.exc_info:
            payload["exception"] = mask_text(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(service_name: str, level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger(service_name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonLogFormatter(service_name))
        logger.addHandler(handler)
        logger.propagate = False
    return logger
