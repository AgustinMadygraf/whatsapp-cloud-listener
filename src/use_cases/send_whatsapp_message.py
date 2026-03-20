"""
Path: src/use_cases/send_whatsapp_message.py
"""

from __future__ import annotations

from src.use_cases.ports.whatsapp_gateway import WhatsAppGateway


def send_whatsapp_text_message(gateway: WhatsAppGateway, to: str, text: str) -> str | None:
    normalized_to = to.strip()
    normalized_text = text.strip()

    if not normalized_to:
        raise ValueError("Recipient phone number cannot be empty")
    if not normalized_text:
        raise ValueError("Message text cannot be empty")

    return gateway.send_text_message(to=normalized_to, text=normalized_text)
