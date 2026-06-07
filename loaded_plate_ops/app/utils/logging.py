"""Structured logging that redacts customer PII before writing."""

from __future__ import annotations

import logging
import re
import sys
from typing import Any

_PII_PATTERNS = [
    (re.compile(r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"), "[PHONE]"),
    (re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    (re.compile(r"\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Za-z]+){1,4}\s+(?:St|Ave|Rd|Blvd|Dr|Ln|Ct|Way|Pl|Cir)\b"), "[ADDRESS]"),
]


class PIIRedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pattern, replacement in _PII_PATTERNS:
            msg = pattern.sub(replacement, msg)
        return msg


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        handler.setFormatter(PIIRedactingFormatter(fmt))
        logger.addHandler(handler)
    return logger


def configure_root_logger(level: str = "INFO") -> None:
    root = logging.getLogger("loaded_plate_ops")
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
