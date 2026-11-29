"""Structured logging utilities with per-scenario capture for Allure attachments."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from io import StringIO
from typing import Iterator

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def get_logger(name: str) -> logging.Logger:
    """Return a configured framework logger without duplicating handlers."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%H:%M:%S"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


class ScenarioLogCapture:
    """Captures logs emitted under the omni_framework namespace during a single test."""

    def __init__(self) -> None:
        self._stream = StringIO()
        self._handler = logging.StreamHandler(self._stream)
        self._handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%H:%M:%S"))
        self._target_loggers = [
            logging.getLogger("omni_framework"),
            logging.getLogger("omni_framework.tests"),
        ]

    @contextmanager
    def capture(self) -> Iterator["ScenarioLogCapture"]:
        """Attach temporary string handler for the duration of a scenario."""
        for lg in self._target_loggers:
            lg.addHandler(self._handler)
        try:
            yield self
        finally:
            for lg in self._target_loggers:
                lg.removeHandler(self._handler)

    def read_text(self) -> str:
        """Return captured log content."""
        return self._stream.getvalue().strip()
