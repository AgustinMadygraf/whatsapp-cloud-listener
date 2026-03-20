import json

import pytest

from src.interface_adapters.gateways.whatsapp_cloud_api_gateway import WhatsAppCloudApiGateway
from src.use_cases.send_whatsapp_message import send_whatsapp_text_message


class _FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def send_text_message(self, to: str, text: str) -> str | None:
        self.calls.append((to, text))
        return "wamid.sent.1"


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_send_whatsapp_text_message_calls_gateway():
    gateway = _FakeGateway()

    message_id = send_whatsapp_text_message(gateway=gateway, to=" 5491112345678 ", text=" hola ")

    assert message_id == "wamid.sent.1"
    assert gateway.calls == [("5491112345678", "hola")]


def test_send_whatsapp_text_message_rejects_empty_inputs():
    gateway = _FakeGateway()

    with pytest.raises(ValueError):
        send_whatsapp_text_message(gateway=gateway, to=" ", text="hola")
    with pytest.raises(ValueError):
        send_whatsapp_text_message(gateway=gateway, to="5491112345678", text=" ")


def test_whatsapp_cloud_api_gateway_builds_payload():
    gateway = WhatsAppCloudApiGateway(
        access_token="token",
        phone_number_id="123456",
        api_version="v20.0",
    )

    payload = gateway._build_payload(to="5491112345678", text="hola")

    assert payload["messaging_product"] == "whatsapp"
    assert payload["to"] == "5491112345678"
    assert payload["type"] == "text"
    assert payload["text"]["body"] == "hola"


def test_whatsapp_cloud_api_gateway_send_text_message_parses_message_id(monkeypatch):
    gateway = WhatsAppCloudApiGateway(access_token="token", phone_number_id="123456")

    def fake_urlopen(request):
        assert request.full_url == "https://graph.facebook.com/v20.0/123456/messages"
        return _FakeResponse({"messages": [{"id": "wamid.abc"}]})

    monkeypatch.setattr(
        "src.interface_adapters.gateways.whatsapp_cloud_api_gateway.urlopen",
        fake_urlopen,
    )

    message_id = gateway.send_text_message(to="5491112345678", text="hola")
    assert message_id == "wamid.abc"
