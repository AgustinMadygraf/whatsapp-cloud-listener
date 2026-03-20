"""
Path: src/infrastructure/settings/logger.py
"""

from __future__ import annotations

import logging

from src.use_cases.ports.logger_port import AppLogger


def configure_logger(logger: logging.Logger, level: int = logging.INFO) -> AppLogger:
    logger.setLevel(level)
    return logger
