"""
config.py
----------
Central configuration for the Smart Invoice Processing & Financial
Document Automation System.

All configurable values are loaded from environment variables (with
sane defaults) so the application can be deployed in different
environments without code changes.

Author: Wajeeha Azhar
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load variables from a .env file if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Application-wide configuration values."""

    APP_NAME = os.getenv(
        "APP_NAME", "Smart Invoice Processing & Financial Document Automation System"
    )
    APP_AUTHOR = os.getenv("APP_AUTHOR", "Wajeeha Azhar")

    # Directories
    BASE_DIR = BASE_DIR
    UPLOAD_DIR = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
    EXPORT_DIR = BASE_DIR / os.getenv("EXPORT_DIR", "exports")
    LOG_DIR = BASE_DIR / os.getenv("LOG_DIR", "logs")
    SAMPLE_DIR = BASE_DIR / "sample_invoices"

    # Database
    DB_PATH = BASE_DIR / os.getenv("DB_PATH", "database/invoices.db")

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = LOG_DIR / "activity.log"

    # Business defaults
    DEFAULT_CURRENCY = os.getenv("DEFAULT_CURRENCY", "USD")
    DEFAULT_PAYMENT_STATUS = os.getenv("DEFAULT_PAYMENT_STATUS", "Unpaid")

    # UI Theme (Black & Gold)
    THEME_PRIMARY = "#D4AF37"      # Gold
    THEME_BACKGROUND = "#0B0B0B"   # Black
    THEME_SECONDARY_BG = "#1A1A1A"
    THEME_TEXT = "#F5F0E1"

    @classmethod
    def ensure_directories(cls):
        """Create required directories if they do not already exist."""
        for directory in [cls.UPLOAD_DIR, cls.EXPORT_DIR, cls.LOG_DIR, cls.SAMPLE_DIR, cls.DB_PATH.parent]:
            directory.mkdir(parents=True, exist_ok=True)


Config.ensure_directories()
