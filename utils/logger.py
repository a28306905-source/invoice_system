"""
utils/logger.py
----------------
Centralized logging configuration for the Smart Invoice Processing System.

Provides a single get_logger() factory so every module logs to the same
rotating log file with a consistent format, covering:
    - Uploaded files
    - Processing history
    - Validation errors
    - Export history
    - Failed processing attempts

Author: Wajeeha Azhar
"""

import logging
from logging.handlers import RotatingFileHandler
import sys

from config import Config

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def _configure_root_logger():
    global _configured
    if _configured:
        return

    Config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    root_logger = logging.getLogger("invoice_system")
    root_logger.setLevel(Config.LOG_LEVEL)

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    file_handler = RotatingFileHandler(
        Config.LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    if not root_logger.handlers:
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger that writes to the shared activity log."""
    _configure_root_logger()
    return logging.getLogger(f"invoice_system.{name}")
