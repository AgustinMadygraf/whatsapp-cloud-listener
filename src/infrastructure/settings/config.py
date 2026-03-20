"""
Path: src/infrastructure/settings/config.py
"""

from __future__ import annotations

import logging
import os

NGROK_ENABLED = True


def load_environment() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass


def get_flask_debug() -> bool:
    return os.getenv("FLASK_DEBUG", "0").lower() in {"1", "true", "yes", "on"}


def get_log_level() -> int:
    return logging.INFO


def get_idempotency_ttl_seconds() -> int:
    raw_value = os.getenv("WEBHOOK_IDEMPOTENCY_TTL_SECONDS", "300")
    try:
        ttl_seconds = int(raw_value)
    except ValueError:
        return 300
    return ttl_seconds if ttl_seconds > 0 else 300


def get_port() -> int:
    raw_value = os.getenv("PORT", "8000")
    try:
        port = int(raw_value)
    except ValueError:
        return 8000
    return port if port > 0 else 8000


def get_cloud_api_access_token() -> str:
    return os.getenv("CLOUD_API_ACCESS_TOKEN", "")


def get_wa_phone_number_id() -> str:
    return os.getenv("WA_PHONE_NUMBER_ID", "")


def is_ngrok_enabled() -> bool:
    return NGROK_ENABLED


def get_ngrok_subdomain() -> str:
    return os.getenv("NGROK_SUBDOMAIN", "").strip()


def get_ngrok_authtoken() -> str:
    return os.getenv("NGROK_AUTHTOKEN", "").strip()
