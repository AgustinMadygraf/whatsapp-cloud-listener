"""
Path: src/infrastructure/settings/logger.py
"""

from __future__ import annotations

import logging
import os
import re

from src.use_cases.ports.logger_port import AppLogger


class _SecretsRedactionFilter(logging.Filter):
    def __init__(self) -> None:
        super().__init__()
        raw_secrets = [
            os.getenv("VERIFY_TOKEN", ""),
            os.getenv("APP_SECRET", ""),
            os.getenv("CLOUD_API_ACCESS_TOKEN", ""),
            os.getenv("ADMIN_API_TOKEN", ""),
            os.getenv("NGROK_AUTHTOKEN", ""),
            os.getenv("OPENCLAW_AGENT_HOOK_TOKEN", ""),
        ]
        self._secrets = [secret for secret in raw_secrets if secret]
        self._bearer_pattern = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+")

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        sanitized = message

        for secret in self._secrets:
            sanitized = sanitized.replace(secret, "[REDACTED]")

        sanitized = self._bearer_pattern.sub(r"\1[REDACTED]", sanitized)

        if sanitized != message:
            record.msg = sanitized
            record.args = ()

        return True


def configure_logger(logger: logging.Logger, level: int = logging.INFO) -> AppLogger:
    logger.setLevel(level)
    filter_names = {type(existing_filter).__name__ for existing_filter in logger.filters}
    if "_SecretsRedactionFilter" not in filter_names:
        logger.addFilter(_SecretsRedactionFilter())
    return logger
