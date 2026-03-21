import json

from src.entities.whatsapp_message import WhatsAppMessage
from src.interface_adapters.gateways.openclaw_agent_hook_gateway import OpenClawAgentHookGateway


def _sample_message() -> WhatsAppMessage:
    return WhatsAppMessage(
        message_id="wamid.test.1",
        sender="5491112345678",
        timestamp="1710000000",
        message_type="text",
        text_body="hola desde whatsapp",
    )


def test_openclaw_hook_gateway_payload_includes_expected_fields():
    gateway = OpenClawAgentHookGateway(
        hook_url="http://127.0.0.1:18789/hooks/agent",
        token="secret-token",
        hook_name="WhatsApp Cloud",
        agent_id="hooks",
        timeout_seconds=9,
    )

    payload = gateway._payload(_sample_message())

    assert payload["name"] == "WhatsApp Cloud"
    assert payload["deliver"] is False
    assert payload["wakeMode"] == "now"
    assert payload["channel"] == "whatsapp"
    assert payload["to"] == "5491112345678"
    assert payload["agentId"] == "hooks"
    assert "wamid.test.1" in str(payload["message"])
    assert "5491112345678" in str(payload["message"])
    assert "hola desde whatsapp" in str(payload["message"])


def test_openclaw_hook_gateway_sends_authorized_post(monkeypatch):
    gateway = OpenClawAgentHookGateway(
        hook_url="http://127.0.0.1:18789/hooks/agent",
        token="secret-token",
        timeout_seconds=7,
    )
    captured: dict[str, object] = {}

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["headers"] = dict(request.header_items())
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _Response()

    monkeypatch.setattr(
        "src.interface_adapters.gateways.openclaw_agent_hook_gateway.urlopen",
        fake_urlopen,
    )

    gateway.forward_whatsapp_message(_sample_message())

    assert captured["url"] == "http://127.0.0.1:18789/hooks/agent"
    assert captured["timeout"] == 7
    headers = captured["headers"]
    assert isinstance(headers, dict)
    assert headers["Authorization"] == "Bearer secret-token"
    assert headers["Content-type"] == "application/json"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["deliver"] is False
    assert body["channel"] == "whatsapp"
    assert body["to"] == "5491112345678"
    assert body["name"] == "WhatsApp Cloud"
