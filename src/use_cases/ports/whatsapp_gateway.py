"""
Path: src/use_cases/ports/whatsapp_gateway.py
"""

from __future__ import annotations

from typing import Protocol


class WhatsAppGateway(Protocol):
    def send_text_message(self, to: str, text: str) -> str | None:
        ...
