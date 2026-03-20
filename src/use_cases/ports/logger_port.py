"""
Path: src/use_cases/ports/logger_port.py
"""

from __future__ import annotations

from typing import Protocol


class AppLogger(Protocol):
    def info(self, msg: str, *args: object, **kwargs: object) -> None:
        ...

    def warning(self, msg: str, *args: object, **kwargs: object) -> None:
        ...

    def error(self, msg: str, *args: object, **kwargs: object) -> None:
        ...
