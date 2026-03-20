"""
Path: tests/test_webhook.py
"""

import hashlib
import hmac
import importlib
import json
import logging

import pytest


@pytest.fixture()
def app_module(monkeypatch):
    monkeypatch.setenv("VERIFY_TOKEN", "test_verify_token")
    monkeypatch.setenv("APP_SECRET", "test_app_secret")
    import run

    return importlib.reload(run)


@pytest.fixture()
def client(app_module):
    return app_module.app.test_client()


def _signature(secret: str, payload: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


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
