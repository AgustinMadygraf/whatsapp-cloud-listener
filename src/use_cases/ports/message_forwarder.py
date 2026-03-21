"""
Path: src/use_cases/ports/message_forwarder.py
"""

from __future__ import annotations

from typing import Protocol

from src.entities.whatsapp_message import WhatsAppMessage


class MessageForwarder(Protocol):
    def forward_whatsapp_message(self, message: WhatsAppMessage) -> None:
        ...
