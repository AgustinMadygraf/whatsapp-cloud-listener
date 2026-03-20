"""
Path: src/use_cases/ports/idempotency_store.py
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class IdempotencyStore(ABC):
    @abstractmethod
    def exists(self, message_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def mark_processed(self, message_id: str, ttl_seconds: int) -> None:
        raise NotImplementedError
