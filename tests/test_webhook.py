"""
Path: tests/test_webhook.py
"""

import hashlib
import hmac
import importlib
import json
import logging
import os
from io import BytesIO
from urllib.error import HTTPError
from urllib.error import URLError

import pytest

from src.use_cases.errors import OutboundAuthError


@pytest.fixture()
def app_module(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("ADMIN_MESSAGES_ALLOW_SENSITIVE", "0")
    monkeypatch.setenv("ADMIN_MESSAGES_LOCAL_ONLY", "0")
    monkeypatch.setenv("ADMIN_MESSAGES_REQUIRE_AUTH", "1")
    import run

    return importlib.reload(run)


@pytest.fixture()
def client(app_module):
    return app_module.app.test_client()


def _signature(secret: str, payload: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _admin_headers() -> dict[str, str]:
    return {"Authorization": "Bearer test_admin_token"}


def test_get_webhook_returns_challenge_with_valid_token(client):
    response = client.get(
        "/webhook",
        query_string={
            "hub.mode": "subscribe",
            "hub.verify_token": "test_verify_token",
            "hub.challenge": "abc123",
        },
    )
    assert response.status_code == 200
    assert response.data == b"abc123"


def test_get_webhook_rejects_invalid_token(client):
    response = client.get(
        "/webhook",
        query_string={
            "hub.mode": "subscribe",
            "hub.verify_token": "invalid",
            "hub.challenge": "abc123",
        },
    )
    assert response.status_code == 403


def test_post_webhook_rejects_invalid_signature(client):
    response = client.post(
        "/webhook",
        data=b'{"entry":[]}',
        headers={"X-Hub-Signature-256": "sha256=invalid"},
        content_type="application/json",
    )
    assert response.status_code == 401


def test_post_webhook_accepts_valid_signature(client):
    payload = {"entry": []}
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.data == b"ok"


def test_post_webhook_rejects_invalid_json(client):
    raw_payload = b"{invalid-json"
    signature = _signature("test_app_secret", raw_payload)

    response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert response.status_code == 400


def test_post_webhook_skips_duplicate_message_id(client, caplog):
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-dup-1",
                                    "type": "text",
                                    "timestamp": "1710000000",
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)
    headers = {"X-Hub-Signature-256": signature}

    with caplog.at_level(logging.INFO):
        first_response = client.post(
            "/webhook",
            data=raw_payload,
            headers=headers,
            content_type="application/json",
        )
        second_response = client.post(
            "/webhook",
            data=raw_payload,
            headers=headers,
            content_type="application/json",
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    messages = [record.getMessage() for record in caplog.records]
    assert sum("Incoming WhatsApp message id=wamid-dup-1" in message for message in messages) == 1
    assert sum("Skipping duplicated WhatsApp message id=wamid-dup-1" in message for message in messages) == 1


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_health_outbound_disabled(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_ENABLED", "0")
    import run

    app_module = importlib.reload(run)
    app_module.app.config["OPENCLAW_REPLY_ENABLED"] = False
    client = app_module.app.test_client()
    response = client.get("/health/outbound")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "disabled"
    assert data["outbound_enabled"] is False


def test_health_outbound_detects_invalid_token_provider(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_ENABLED", "1")
    monkeypatch.setenv("OPENCLAW_REPLY_TOKEN", "reply-secret")
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", "cloud-token")
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "123456")
    import run

    class _BrokenTokenProvider:
        def get_access_token(self) -> str:
            raise OutboundAuthError("invalid token")

    app_module = importlib.reload(run)
    app_module.app.config["WHATSAPP_TOKEN_PROVIDER"] = _BrokenTokenProvider()
    client = app_module.app.test_client()

    response = client.get("/health/outbound")
    assert response.status_code == 503
    data = response.get_json()
    assert data["status"] == "fail"
    assert data["error_code"] == "WHATSAPP_TOKEN_INVALID"


def test_admin_messages_returns_recent_received_messages(client):
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-admin-1",
                                    "type": "text",
                                    "timestamp": "1710000001",
                                    "from": "5491111111111",
                                    "text": {"body": "hola admin"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    post_response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert post_response.status_code == 200

    response = client.get("/admin/messages?limit=10", headers=_admin_headers())
    assert response.status_code == 200
    data = response.get_json()
    assert data["count"] >= 1
    assert data["returned"] >= 1
    assert data["total_stored"] >= data["returned"]
    assert data["limit"] == 10
    assert data["include_sensitive"] is False
    assert "request_id" in data
    assert "generated_at" in data
    assert "has_more" in data
    assert any(item["id"] == "wamid-admin-1" for item in data["items"])


def test_admin_messages_limit_fallback_when_invalid(client):
    response = client.get("/admin/messages?limit=abc", headers=_admin_headers())
    assert response.status_code == 200
    data = response.get_json()
    assert "count" in data
    assert data["limit"] == 50


def test_admin_messages_masks_sensitive_fields_by_default(client):
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-admin-mask-1",
                                    "type": "text",
                                    "timestamp": "1710000002",
                                    "from": "5491187654321",
                                    "text": {"body": "mensaje sensible"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    post_response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert post_response.status_code == 200

    response = client.get("/admin/messages?limit=10", headers=_admin_headers())
    data = response.get_json()
    target = next(item for item in data["items"] if item["id"] == "wamid-admin-mask-1")
    assert target["from"] == "*********4321"
    assert target["text"] == "mens...le"


def test_admin_messages_blocks_include_sensitive_by_default(client):
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-admin-sensitive-1",
                                    "type": "text",
                                    "timestamp": "1710000003",
                                    "from": "5491177778888",
                                    "text": {"body": "texto real"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    post_response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert post_response.status_code == 200

    response = client.get("/admin/messages?limit=10&include_sensitive=1", headers=_admin_headers())
    data = response.get_json()
    assert data["include_sensitive"] is False
    target = next(item for item in data["items"] if item["id"] == "wamid-admin-sensitive-1")
    assert target["from"] == "*********8888"
    assert target["text"] == "text...al"


def test_admin_messages_requires_credentials(client):
    response = client.get("/admin/messages?limit=10")
    assert response.status_code == 401


def test_admin_metrics_requires_credentials(client):
    response = client.get("/admin/metrics")
    assert response.status_code == 401


def test_admin_metrics_returns_snapshot(client):
    response = client.get("/admin/metrics", headers=_admin_headers())
    assert response.status_code == 200
    data = response.get_json()
    assert "request_id" in data
    assert "generated_at" in data
    assert "outbound_metrics" in data
    assert "received_messages_total_stored" in data


def test_admin_messages_rejects_invalid_credentials(client):
    response = client.get("/admin/messages?limit=10", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 403


def test_admin_messages_rejects_non_local_when_local_only_enabled(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("ADMIN_MESSAGES_ALLOW_SENSITIVE", "0")
    monkeypatch.setenv("ADMIN_MESSAGES_LOCAL_ONLY", "1")
    import run

    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    response = client.get(
        "/admin/messages?limit=10",
        headers=_admin_headers(),
        environ_base={"REMOTE_ADDR": "8.8.8.8"},
    )
    assert response.status_code == 403


def test_admin_messages_include_sensitive_when_enabled(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("ADMIN_MESSAGES_ALLOW_SENSITIVE", "1")
    import run

    app_module = importlib.reload(run)
    app_module.app.config["ADMIN_MESSAGES_ALLOW_SENSITIVE"] = True
    client = app_module.app.test_client()

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-admin-sensitive-2",
                                    "type": "text",
                                    "timestamp": "1710000004",
                                    "from": "5491166667777",
                                    "text": {"body": "texto visible"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    post_response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert post_response.status_code == 200

    response = client.get("/admin/messages?limit=10&include_sensitive=1", headers=_admin_headers())
    data = response.get_json()
    assert data["include_sensitive"] is True
    target = next(item for item in data["items"] if item["id"] == "wamid-admin-sensitive-2")
    assert target["from"] == "5491166667777"
    assert target["text"] == "texto visible"


def test_admin_messages_allow_without_credentials_when_auth_disabled(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("ADMIN_MESSAGES_ALLOW_SENSITIVE", "0")
    monkeypatch.setenv("ADMIN_MESSAGES_LOCAL_ONLY", "0")
    monkeypatch.setenv("ADMIN_MESSAGES_REQUIRE_AUTH", "0")
    import run

    app_module = importlib.reload(run)
    app_module.app.config["ADMIN_MESSAGES_REQUIRE_AUTH"] = False
    app_module.app.config["ADMIN_MESSAGES_LOCAL_ONLY"] = False
    client = app_module.app.test_client()

    response = client.get("/admin/messages?limit=10")
    assert response.status_code == 200


def test_create_app_autogenerates_admin_api_token_when_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.delenv("ADMIN_API_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)

    from src.infrastructure.flask.app import create_app

    app = create_app()
    generated = app.config["ADMIN_API_TOKEN"]

    assert generated
    assert generated != "replace_me"
    assert os.getenv("ADMIN_API_TOKEN") == generated

    env_file = tmp_path / ".env"
    assert env_file.exists()
    assert f"ADMIN_API_TOKEN={generated}" in env_file.read_text(encoding="utf-8")


def test_ngrok_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("NGROK_ENABLED", raising=False)

    from src.infrastructure.settings.config import is_ngrok_enabled

    assert is_ngrok_enabled() is False


def test_ngrok_can_be_enabled_from_env(monkeypatch):
    from src.infrastructure.settings.config import is_ngrok_enabled

    assert is_ngrok_enabled() is False


def test_webhook_post_rate_limit_returns_429(client):
    payload = {"entry": []}
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)
    client.application.config["WEBHOOK_POST_RATE_LIMIT_PER_MINUTE"] = 1

    first = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    second = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )

    assert first.status_code == 200
    assert second.status_code == 429


def test_admin_messages_rate_limit_returns_429(client):
    client.application.config["ADMIN_RATE_LIMIT_PER_MINUTE"] = 1
    first = client.get("/admin/messages?limit=1", headers=_admin_headers())
    second = client.get("/admin/messages?limit=1", headers=_admin_headers())
    assert first.status_code == 200
    assert second.status_code == 429


def test_startup_checks_warn_when_outbound_whatsapp_env_vars_are_missing(monkeypatch, caplog):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.delenv("CLOUD_API_ACCESS_TOKEN", raising=False)

    import src.infrastructure.settings.config as settings_config
    from src.infrastructure.flask.app import create_app
    from src.infrastructure.flask.health.startup_checks import run_startup_webhook_checks

    monkeypatch.setattr(settings_config, "_OPENCLAW_REPLY_ENABLED", False)
    app = create_app()

    with caplog.at_level(logging.WARNING):
        run_startup_webhook_checks(app)

    messages = [record.getMessage() for record in caplog.records]
    assert any("missing optional outbound env vars" in message for message in messages)


def test_webhook_forwards_messages_to_openclaw_hook(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_AGENT_HOOK_TOKEN", "hook-secret")

    import src.interface_adapters.gateways.openclaw_agent_hook_gateway as hook_gateway
    import run

    captured: dict[str, object] = {}

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def _fake_urlopen(request, timeout):  # noqa: ANN001
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["headers"] = dict(request.header_items())
        body = request.data.decode("utf-8") if request.data else "{}"
        captured["body"] = json.loads(body)
        return _Response()

    monkeypatch.setattr(hook_gateway, "urlopen", _fake_urlopen)
    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-forward-1",
                                    "type": "text",
                                    "timestamp": "1710000100",
                                    "from": "5491100000001",
                                    "text": {"body": "reenviar a openclaw"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert captured["url"] == "http://127.0.0.1:18789/hooks/agent"
    assert captured["timeout"] == 10
    headers = captured["headers"]
    assert isinstance(headers, dict)
    assert headers["Authorization"] == "Bearer hook-secret"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["agentId"] == "hooks"
    assert body["deliver"] is False
    assert body["channel"] == "whatsapp"
    assert body["to"] == "5491100000001"
    assert "wamid-forward-1" in body["message"]
    assert "reenviar a openclaw" in body["message"]


def test_webhook_does_not_fail_when_openclaw_hook_fails(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_AGENT_HOOK_ENABLED", "1")
    monkeypatch.setenv("OPENCLAW_AGENT_HOOK_URL", "http://127.0.0.1:18789/hooks/agent")
    monkeypatch.setenv("OPENCLAW_AGENT_HOOK_TOKEN", "hook-secret")

    import src.interface_adapters.gateways.openclaw_agent_hook_gateway as hook_gateway
    import run

    def _failing_urlopen(request, timeout):  # noqa: ANN001, ARG001
        raise URLError("connection refused")

    monkeypatch.setattr(hook_gateway, "urlopen", _failing_urlopen)
    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid-forward-fail-1",
                                    "type": "text",
                                    "timestamp": "1710000101",
                                    "from": "5491100000002",
                                    "text": {"body": "no debe romper"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_payload = json.dumps(payload).encode("utf-8")
    signature = _signature("test_app_secret", raw_payload)

    response = client.post(
        "/webhook",
        data=raw_payload,
        headers={"X-Hub-Signature-256": signature},
        content_type="application/json",
    )
    assert response.status_code == 200


def test_openclaw_reply_sends_whatsapp_message(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_TOKEN", "reply-secret")
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", "cloud-token")

    import run

    captured: dict[str, str] = {}

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            return b'{"messages":[{"id":"wamid.reply.1"}]}'

    def _fake_urlopen(request, timeout=None):  # noqa: ANN001, ARG001
        captured["url"] = request.full_url
        captured["authorization"] = request.get_header("Authorization")
        captured["body"] = request.data.decode("utf-8")
        return _Response()

    monkeypatch.setattr(
        "src.interface_adapters.gateways.whatsapp_cloud_api_gateway.urlopen",
        _fake_urlopen,
    )
    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    response = client.post(
        "/openclaw/reply",
        json={"to": "5491112345678", "text": " Hola desde OpenClaw "},
        headers={"Authorization": "Bearer reply-secret"},
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "sent"
    assert response.get_json()["message_id"] == "wamid.reply.1"
    assert captured["url"] == "https://graph.facebook.com/v20.0/969526552905452/messages"
    assert captured["authorization"] == "Bearer cloud-token"
    assert '"to": "5491112345678"' in captured["body"]
    assert '"body": "Hola desde OpenClaw"' in captured["body"]

    health_response = client.get("/health/outbound")
    health_data = health_response.get_json()
    assert health_response.status_code == 200
    assert health_data["metrics"]["whatsapp_outbound_total"] >= 1

    metrics_response = client.get("/admin/metrics", headers=_admin_headers())
    metrics_data = metrics_response.get_json()
    assert metrics_response.status_code == 200
    assert metrics_data["outbound_metrics"]["whatsapp_outbound_total"] >= 1


def test_openclaw_reply_requires_auth(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_TOKEN", "reply-secret")
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", "cloud-token")

    import run

    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    response = client.post(
        "/openclaw/reply",
        json={"to": "5491112345678", "text": "hola"},
    )

    assert response.status_code == 401


def test_openclaw_reply_validates_payload(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_TOKEN", "reply-secret")
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", "cloud-token")

    import run

    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    response = client.post(
        "/openclaw/reply",
        json={"to": "5491112345678", "text": " "},
        headers={"Authorization": "Bearer reply-secret"},
    )

    assert response.status_code == 400


def test_openclaw_reply_surfaces_whatsapp_cloud_errors(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_TOKEN", "reply-secret")
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", "cloud-token")

    import run

    def _fake_urlopen(request, timeout=None):  # noqa: ANN001, ARG001
        raise HTTPError(
            url=request.full_url,
            code=400,
            msg="Bad Request",
            hdrs=None,
            fp=BytesIO(b'{"error":{"message":"Invalid phone number"}}'),
        )

    monkeypatch.setattr(
        "src.interface_adapters.gateways.whatsapp_cloud_api_gateway.urlopen",
        _fake_urlopen,
    )
    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    response = client.post(
        "/openclaw/reply",
        json={"to": "5491112345678", "text": "hola"},
        headers={"Authorization": "Bearer reply-secret"},
    )

    assert response.status_code == 502
    data = response.get_json()
    assert data["error_code"] == "WHATSAPP_PROVIDER_ERROR"
    assert data["reason"] == "provider_4xx"
    assert "request_id" in data
    assert "WhatsApp Cloud API HTTP 400" in data["error"]


def test_openclaw_reply_maps_expired_token_to_503(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "test_admin_token")
    monkeypatch.setenv("OPENCLAW_REPLY_TOKEN", "reply-secret")
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", "cloud-token")

    import run

    def _fake_urlopen(request, timeout=None):  # noqa: ANN001, ARG001
        raise HTTPError(
            url=request.full_url,
            code=401,
            msg="Unauthorized",
            hdrs=None,
            fp=BytesIO(
                (
                    b'{"error":{"message":"token expired","type":"OAuthException",'
                    b'"code":190,"error_subcode":463}}'
                ),
            ),
        )

    monkeypatch.setattr(
        "src.interface_adapters.gateways.whatsapp_cloud_api_gateway.urlopen",
        _fake_urlopen,
    )
    app_module = importlib.reload(run)
    client = app_module.app.test_client()

    response = client.post(
        "/openclaw/reply",
        json={"to": "5491112345678", "text": "hola"},
        headers={"Authorization": "Bearer reply-secret"},
    )

    assert response.status_code == 503
    data = response.get_json()
    assert data["error_code"] == "WHATSAPP_TOKEN_EXPIRED"
    assert "request_id" in data
    assert "WhatsApp Cloud API HTTP 401" in data["error"]
