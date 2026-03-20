from __future__ import annotations

from typing import Protocol

from src.entities.whatsapp_message import WhatsAppMessage


class ReceivedMessagesStore(Protocol):
    def add(self, message: WhatsAppMessage) -> None:
        ...

    def list_recent(self, limit: int = 50) -> list[WhatsAppMessage]:
        ...

    def count(self) -> int:
        ...
