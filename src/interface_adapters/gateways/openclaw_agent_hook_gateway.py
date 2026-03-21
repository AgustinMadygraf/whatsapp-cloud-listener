"""
Path: src/interface_adapters/gateways/openclaw_agent_hook_gateway.py
"""

from __future__ import annotations

import json
from urllib.request import Request, urlopen

from src.entities.whatsapp_message import WhatsAppMessage


class OpenClawAgentHookGateway:
    def __init__(
        self,
        hook_url: str,
        token: str,
        *,
        timeout_seconds: int = 10,
        hook_name: str = "WhatsApp Cloud",
        agent_id: str | None = None,
    ) -> None:
        self._hook_url = hook_url
        self._token = token
        self._timeout_seconds = timeout_seconds
        self._hook_name = hook_name
        self._agent_id = agent_id.strip() if agent_id else None

    def _build_message(self, message: WhatsAppMessage) -> str:
        text = message.text_body.strip() if message.text_body else "[no-text-body]"
        sender = message.sender or "unknown"
        return (
            "Incoming WhatsApp Cloud message. "
            f"id={message.message_id} from={sender} type={message.message_type} "
            f"timestamp={message.timestamp} text={text}"
        )

    def _payload(self, message: WhatsAppMessage) -> dict[str, object]:
        payload: dict[str, object] = {
            "message": self._build_message(message),
            "name": self._hook_name,
            "wakeMode": "now",
            "deliver": False,
            "channel": "whatsapp",
            "to": message.sender or "unknown",
        }
        if self._agent_id:
            payload["agentId"] = self._agent_id
        return payload

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
        }

    def forward_whatsapp_message(self, message: WhatsAppMessage) -> None:
        body = json.dumps(self._payload(message)).encode("utf-8")
        request = Request(
            url=self._hook_url,
            data=body,
            headers=self._headers(),
            method="POST",
        )
        with urlopen(request, timeout=self._timeout_seconds):
            return
