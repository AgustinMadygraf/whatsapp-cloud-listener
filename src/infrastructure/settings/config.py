"""
Path: src/infrastructure/settings/config.py
"""

from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path

NGROK_ENABLED = True
_ADMIN_TOKEN_PLACEHOLDERS = {
    "",
    "replace_me",
    "changeme",
    "change_me",
    "your_token_here",
    "admin_api_token",
}


def _is_placeholder_token(value: str) -> bool:
    return value.strip().lower() in _ADMIN_TOKEN_PLACEHOLDERS


def _persist_env_var(key: str, value: str) -> None:
    env_path = Path(".env")
    line = f"{key}={value}"
    if not env_path.exists():
        env_path.write_text(f"{line}\n", encoding="utf-8")
        return

    lines = env_path.read_text(encoding="utf-8").splitlines()
    updated = False
    new_lines: list[str] = []
    for raw_line in lines:
        stripped = raw_line.strip()
        if stripped.startswith("#") or "=" not in raw_line:
            new_lines.append(raw_line)
            continue
        current_key = raw_line.split("=", 1)[0].strip()
        if current_key == key:
            new_lines.append(line)
            updated = True
        else:
            new_lines.append(raw_line)
    if not updated:
        new_lines.append(line)
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def load_environment() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    get_admin_api_token()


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


def get_admin_api_token() -> str:
    current_value = os.getenv("ADMIN_API_TOKEN", "").strip()
    if not _is_placeholder_token(current_value):
        return current_value

    generated_token = secrets.token_urlsafe(48)
    os.environ["ADMIN_API_TOKEN"] = generated_token
    _persist_env_var("ADMIN_API_TOKEN", generated_token)
    return generated_token


def is_admin_include_sensitive_enabled() -> bool:
    return os.getenv("ADMIN_MESSAGES_ALLOW_SENSITIVE", "0").lower() in {"1", "true", "yes", "on"}


def is_admin_messages_local_only() -> bool:
    return os.getenv("ADMIN_MESSAGES_LOCAL_ONLY", "1").lower() in {"1", "true", "yes", "on"}


def is_admin_messages_auth_required() -> bool:
    return os.getenv("ADMIN_MESSAGES_REQUIRE_AUTH", "1").lower() in {"1", "true", "yes", "on"}


def is_ngrok_enabled() -> bool:
    return NGROK_ENABLED


def get_ngrok_subdomain() -> str:
    return os.getenv("NGROK_SUBDOMAIN", "").strip()


def get_ngrok_authtoken() -> str:
    return os.getenv("NGROK_AUTHTOKEN", "").strip()
