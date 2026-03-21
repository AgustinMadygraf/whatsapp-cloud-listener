"""
Path: tests/test_webhook.py
"""

import hashlib
import hmac
import importlib
import json
import logging
import os

import pytest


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
