"""
Path: src/interface_adapters/gateways/whatsapp_cloud_api_gateway.py
"""

from __future__ import annotations

import json
from typing import Any
from urllib.request import Request, urlopen


class WhatsAppCloudApiGateway:
    def __init__(self, access_token: str, phone_number_id: str, api_version: str = "v20.0") -> None:
        self._access_token = access_token
        self._phone_number_id = phone_number_id
        self._api_version = api_version

    def _messages_url(self) -> str:
        return f"https://graph.facebook.com/{self._api_version}/{self._phone_number_id}/messages"

    def _request_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }

    def _build_payload(self, to: str, text: str) -> dict[str, Any]:
        return {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }

    def send_text_message(self, to: str, text: str) -> str | None:
        payload = self._build_payload(to=to, text=text)
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            url=self._messages_url(),
            data=body,
            headers=self._request_headers(),
            method="POST",
        )

        with urlopen(request) as response:
            raw_response = response.read()

        if not raw_response:
            return None

        response_json = json.loads(raw_response.decode("utf-8"))
        messages = response_json.get("messages")
        if isinstance(messages, list) and messages:
            first = messages[0]
            if isinstance(first, dict):
                message_id = first.get("id")
                if isinstance(message_id, str):
                    return message_id
        return None
