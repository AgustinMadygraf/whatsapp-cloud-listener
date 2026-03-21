"""
Path: src/use_cases/ports/token_provider.py
"""

from __future__ import annotations

from typing import Protocol


class TokenProvider(Protocol):
    def get_access_token(self) -> str:
        ...
