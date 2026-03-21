from __future__ import annotations

import time
from heapq import heappop, heappush
from typing import Dict

from src.use_cases.ports.idempotency_store import IdempotencyStore


class InMemoryIdempotencyStore(IdempotencyStore):
    def __init__(self) -> None:
        self._expires_at: Dict[str, float] = {}
        self._expiry_heap: list[tuple[float, str]] = []

    def _cleanup_expired(self, now: float) -> None:
        while self._expiry_heap and self._expiry_heap[0][0] <= now:
            expiry, message_id = heappop(self._expiry_heap)
            current_expiry = self._expires_at.get(message_id)
            if current_expiry is not None and current_expiry == expiry:
                self._expires_at.pop(message_id, None)

    def exists(self, message_id: str) -> bool:
        now = time.time()
        self._cleanup_expired(now)
        expiry = self._expires_at.get(message_id)
        return expiry is not None and expiry > now

    def mark_processed(self, message_id: str, ttl_seconds: int) -> None:
        now = time.time()
        self._cleanup_expired(now)
        expiry = now + ttl_seconds
        self._expires_at[message_id] = expiry
        heappush(self._expiry_heap, (expiry, message_id))
