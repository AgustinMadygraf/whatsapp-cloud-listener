"""
Path: src/interface_adapters/gateways/whatsapp_cloud_api_gateway.py
"""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.use_cases.errors import ExpiredAccessTokenError, OutboundAuthError, TemporaryProviderError
from src.use_cases.ports.token_provider import TokenProvider


class WhatsAppCloudApiGateway:
    def __init__(
        self,
        token_provider: TokenProvider,
        phone_number_id: str,
        api_version: str = "v20.0",
        timeout_seconds: int = 10,
    ) -> None:
        self._token_provider = token_provider
        self._phone_number_id = phone_number_id
        self._api_version = api_version
        self._timeout_seconds = timeout_seconds

    def _messages_url(self) -> str:
        return f"https://graph.facebook.com/{self._api_version}/{self._phone_number_id}/messages"

    def _request_headers(self, access_token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

    def _build_payload(self, to: str, text: str) -> dict[str, Any]:
        return {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }

    def _extract_meta_error_codes(self, error_detail: str) -> tuple[int | None, int | None]:
        try:
            payload = json.loads(error_detail)
        except json.JSONDecodeError:
            return None, None

        if not isinstance(payload, dict):
            return None, None
        error = payload.get("error")
        if not isinstance(error, dict):
            return None, None

        code = error.get("code")
        subcode = error.get("error_subcode")
        code_value = code if isinstance(code, int) else None
        subcode_value = subcode if isinstance(subcode, int) else None
        return code_value, subcode_value

    def send_text_message(self, to: str, text: str) -> str | None:
        access_token = self._token_provider.get_access_token().strip()
        if not access_token:
            raise OutboundAuthError("Missing outbound access token")

        payload = self._build_payload(to=to, text=text)
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            url=self._messages_url(),
            data=body,
            headers=self._request_headers(access_token=access_token),
            method="POST",
        )

        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                raw_response = response.read()
        except HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace").strip()
            status = getattr(exc, "code", "unknown")
            detail = error_body or str(exc)
            meta_code, meta_subcode = self._extract_meta_error_codes(detail)
            if status == 401 and meta_code == 190 and meta_subcode == 463:
                raise ExpiredAccessTokenError(
                    f"WhatsApp Cloud API HTTP {status}: {detail}",
                    provider="whatsapp_cloud_api",
                    http_status=401,
                    meta_code=meta_code,
                    meta_subcode=meta_subcode,
                ) from exc
            if status == 401:
                raise OutboundAuthError(
                    f"WhatsApp Cloud API HTTP {status}: {detail}",
                    provider="whatsapp_cloud_api",
                    http_status=401,
                    meta_code=meta_code,
                    meta_subcode=meta_subcode,
                ) from exc
            raise TemporaryProviderError(
                f"WhatsApp Cloud API HTTP {status}: {detail}",
                provider="whatsapp_cloud_api",
                http_status=status if isinstance(status, int) else None,
                meta_code=meta_code,
                meta_subcode=meta_subcode,
            ) from exc
        except URLError as exc:
            raise TemporaryProviderError(
                f"WhatsApp Cloud API network error: {exc.reason}",
                provider="whatsapp_cloud_api",
            ) from exc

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
