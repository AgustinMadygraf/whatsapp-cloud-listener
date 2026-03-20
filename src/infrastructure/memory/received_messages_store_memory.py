from __future__ import annotations

from collections import deque
from threading import Lock

from src.entities.whatsapp_message import WhatsAppMessage


class InMemoryReceivedMessagesStore:
    def __init__(self, max_items: int = 500) -> None:
        self.max_items = max_items
        self._items: deque[WhatsAppMessage] = deque(maxlen=max_items)
        self._lock = Lock()

    def add(self, message: WhatsAppMessage) -> None:
        with self._lock:
            self._items.append(message)

    def list_recent(self, limit: int = 50) -> list[WhatsAppMessage]:
        safe_limit = max(1, min(limit, 500))
        with self._lock:
            items = list(self._items)
        return items[-safe_limit:]

    def count(self) -> int:
        with self._lock:
            return len(self._items)
