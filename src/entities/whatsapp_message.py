"""
Path: src/entities/whatsapp_message.py
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class WhatsAppMessage:
    message_id: str
    message_type: str
    timestamp: str
    sender: str | None
    text_body: str | None

    @staticmethod
    def from_payload(payload: dict[str, Any]) -> "WhatsAppMessage | None":
        message_id = payload.get("id")
        message_type = payload.get("type")
        timestamp = payload.get("timestamp")

        if not isinstance(message_id, str) or not message_id:
            return None
        if not isinstance(message_type, str) or not message_type:
            return None
        if not isinstance(timestamp, str) or not timestamp:
            return None

        sender = payload.get("from")
        sender_value = sender if isinstance(sender, str) and sender else None

        text = payload.get("text")
        text_body: str | None = None
        if isinstance(text, dict):
            body = text.get("body")
            if isinstance(body, str) and body:
                text_body = body

        return WhatsAppMessage(
            message_id=message_id,
            message_type=message_type,
            timestamp=timestamp,
            sender=sender_value,
            text_body=text_body,
        )
