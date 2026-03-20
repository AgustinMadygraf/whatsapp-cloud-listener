from __future__ import annotations

import time
from typing import Dict

from src.use_cases.ports.idempotency_store import IdempotencyStore


class InMemoryIdempotencyStore(IdempotencyStore):
    def __init__(self) -> None:
        self._expires_at: Dict[str, float] = {}

    def _cleanup_expired(self, now: float) -> None:
        expired_ids = [message_id for message_id, expiry in self._expires_at.items() if expiry <= now]
        for message_id in expired_ids:
            self._expires_at.pop(message_id, None)

    def exists(self, message_id: str) -> bool:
        now = time.time()
        self._cleanup_expired(now)
        expiry = self._expires_at.get(message_id)
        return expiry is not None and expiry > now

    def mark_processed(self, message_id: str, ttl_seconds: int) -> None:
        now = time.time()
        self._cleanup_expired(now)
        self._expires_at[message_id] = now + ttl_seconds
