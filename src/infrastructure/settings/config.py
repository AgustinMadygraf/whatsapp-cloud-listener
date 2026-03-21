"""
Path: src/infrastructure/settings/config.py
"""

from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path

# Non-secret configuration is hardcoded here by design.
_FLASK_DEBUG = False
_WEBHOOK_IDEMPOTENCY_TTL_SECONDS = 300
_PORT = 8000
_WA_PHONE_NUMBER_ID = "969526552905452"
_ADMIN_MESSAGES_ALLOW_SENSITIVE = False
_ADMIN_MESSAGES_LOCAL_ONLY = True
_ADMIN_MESSAGES_REQUIRE_AUTH = True
_OPENCLAW_AGENT_HOOK_ENABLED = True
_OPENCLAW_AGENT_HOOK_URL = "http://127.0.0.1:18789/hooks/agent"
_OPENCLAW_AGENT_HOOK_AGENT_ID = "hooks"
_OPENCLAW_AGENT_HOOK_TIMEOUT_SECONDS = 10
_OPENCLAW_REPLY_ENABLED = True
_NGROK_ENABLED = False
_NGROK_SUBDOMAIN = "unhued-tashia-beforehand.ngrok-free.app"
_WHATSAPP_CLOUD_API_TIMEOUT_SECONDS = 10
_WEBHOOK_POST_RATE_LIMIT_PER_MINUTE = 120
_WEBHOOK_GET_RATE_LIMIT_PER_MINUTE = 60
_ADMIN_RATE_LIMIT_PER_MINUTE = 30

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
    return _FLASK_DEBUG


def get_log_level() -> int:
    return logging.INFO


def get_idempotency_ttl_seconds() -> int:
    return _WEBHOOK_IDEMPOTENCY_TTL_SECONDS


def get_port() -> int:
    return _PORT


def get_cloud_api_access_token() -> str:
    return os.getenv("CLOUD_API_ACCESS_TOKEN", "")


def get_verify_token() -> str:
    return os.getenv("VERIFY_TOKEN", "").strip()


def get_app_secret() -> str:
    return os.getenv("APP_SECRET", "").strip()


def get_wa_phone_number_id() -> str:
    return _WA_PHONE_NUMBER_ID


def get_admin_api_token() -> str:
    current_value = os.getenv("ADMIN_API_TOKEN", "").strip()
    if not _is_placeholder_token(current_value):
        return current_value

    generated_token = secrets.token_urlsafe(48)
    os.environ["ADMIN_API_TOKEN"] = generated_token
    _persist_env_var("ADMIN_API_TOKEN", generated_token)
    return generated_token


def is_admin_include_sensitive_enabled() -> bool:
    return _ADMIN_MESSAGES_ALLOW_SENSITIVE


def is_admin_messages_local_only() -> bool:
    return _ADMIN_MESSAGES_LOCAL_ONLY


def is_admin_messages_auth_required() -> bool:
    return _ADMIN_MESSAGES_REQUIRE_AUTH


def is_openclaw_agent_hook_enabled() -> bool:
    return _OPENCLAW_AGENT_HOOK_ENABLED


def get_openclaw_agent_hook_url() -> str:
    return _OPENCLAW_AGENT_HOOK_URL


def get_openclaw_agent_hook_token() -> str:
    return os.getenv("OPENCLAW_AGENT_HOOK_TOKEN", "").strip()


def get_openclaw_agent_hook_agent_id() -> str:
    return _OPENCLAW_AGENT_HOOK_AGENT_ID


def get_openclaw_agent_hook_timeout_seconds() -> int:
    return _OPENCLAW_AGENT_HOOK_TIMEOUT_SECONDS


def is_openclaw_reply_enabled() -> bool:
    return _OPENCLAW_REPLY_ENABLED


def get_openclaw_reply_token() -> str:
    return os.getenv("OPENCLAW_REPLY_TOKEN", "").strip()


def is_ngrok_enabled() -> bool:
    return _NGROK_ENABLED


def get_ngrok_subdomain() -> str:
    return _NGROK_SUBDOMAIN


def get_ngrok_authtoken() -> str:
    return os.getenv("NGROK_AUTHTOKEN", "").strip()


def get_webhook_post_rate_limit_per_minute() -> int:
    return _WEBHOOK_POST_RATE_LIMIT_PER_MINUTE


def get_webhook_get_rate_limit_per_minute() -> int:
    return _WEBHOOK_GET_RATE_LIMIT_PER_MINUTE


def get_admin_rate_limit_per_minute() -> int:
    return _ADMIN_RATE_LIMIT_PER_MINUTE


def get_whatsapp_cloud_api_timeout_seconds() -> int:
    return _WHATSAPP_CLOUD_API_TIMEOUT_SECONDS
