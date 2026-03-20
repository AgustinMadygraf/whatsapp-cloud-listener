"""
Path: src/infrastructure/flask/app.py
"""

from __future__ import annotations

from flask import Flask

from src.infrastructure.flask.webhook_routes import webhook_bp
from src.infrastructure.settings.config import get_idempotency_ttl_seconds, get_log_level
from src.infrastructure.settings.logger import configure_logger


def create_app() -> Flask:
    app = Flask(__name__)
    configure_logger(app.logger, level=get_log_level())
    app.config["WEBHOOK_IDEMPOTENCY_TTL_SECONDS"] = get_idempotency_ttl_seconds()
    app.register_blueprint(webhook_bp)
    return app
