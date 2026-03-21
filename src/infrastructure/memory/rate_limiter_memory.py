from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque


class InMemoryRateLimiter:
    def __init__(self, window_seconds: int = 60) -> None:
        self._window_seconds = window_seconds
        self._buckets: dict[str, Deque[float]] = defaultdict(deque)

    def is_allowed(self, key: str, limit: int, now: float | None = None) -> bool:
        if limit <= 0:
            return False
        current = time.time() if now is None else now
        bucket = self._buckets[key]
        threshold = current - self._window_seconds
        while bucket and bucket[0] <= threshold:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(current)
        return True
