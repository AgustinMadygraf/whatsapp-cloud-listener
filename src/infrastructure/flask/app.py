"""
Path: src/infrastructure/flask/app.py
"""

from __future__ import annotations

from flask import Flask

from src.infrastructure.flask.webhook_routes import webhook_bp
from src.infrastructure.settings.config import (
    get_admin_api_token,
    get_idempotency_ttl_seconds,
    get_log_level,
    is_admin_include_sensitive_enabled,
    is_admin_messages_auth_required,
    is_admin_messages_local_only,
)
from src.infrastructure.settings.logger import configure_logger


def create_app() -> Flask:
    admin_api_token = get_admin_api_token()
    app = Flask(__name__)
    configure_logger(app.logger, level=get_log_level())
    app.config["WEBHOOK_IDEMPOTENCY_TTL_SECONDS"] = get_idempotency_ttl_seconds()
    app.config["ADMIN_API_TOKEN"] = admin_api_token
    app.config["ADMIN_MESSAGES_ALLOW_SENSITIVE"] = is_admin_include_sensitive_enabled()
    app.config["ADMIN_MESSAGES_LOCAL_ONLY"] = is_admin_messages_local_only()
    app.config["ADMIN_MESSAGES_REQUIRE_AUTH"] = is_admin_messages_auth_required()
    app.register_blueprint(webhook_bp)
    return app
