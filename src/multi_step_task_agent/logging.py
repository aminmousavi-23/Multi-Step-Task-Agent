"""Small logging boundary used by the application and infrastructure layers."""

from __future__ import annotations

import logging
import os

_DEFAULT_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def configure_logging(level: str | None = None) -> None:
    """Configure process-wide logging once using a safe, text-only format.

    The level can be supplied by the caller or through ``TASK_AGENT_LOG_LEVEL``.
    Invalid values fall back to ``INFO``.
    """

    requested = (level or os.getenv("TASK_AGENT_LOG_LEVEL", "INFO")).upper()
    numeric_level = getattr(logging, requested, logging.INFO)
    logging.basicConfig(level=numeric_level, format=_DEFAULT_FORMAT, force=True)
