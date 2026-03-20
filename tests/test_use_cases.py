"""
Path: tests/test_use_cases.py
"""

import hashlib
import hmac
import logging

from src.entities.whatsapp_message import WhatsAppMessage
from src.infrastructure.memory.idempotency_store_memory import InMemoryIdempotencyStore
from src.interface_adapters.controllers.webhook_controller import process_webhook_event
from src.use_cases.validate_signature import has_valid_signature
from src.use_cases.verify_webhook import verify_webhook_subscription


def test_verify_webhook_subscription_ok():
    body, status = verify_webhook_subscription(
        mode="subscribe",
        token="token-ok",
        challenge="challenge-ok",
        verify_token="token-ok",
    )
    assert status == 200
    assert body == "challenge-ok"


def test_verify_webhook_subscription_forbidden():
    body, status = verify_webhook_subscription(
        mode="subscribe",
        token="token-bad",
        challenge="challenge-ok",
        verify_token="token-ok",
    )
    assert status == 403
    assert body == "forbidden"


def test_has_valid_signature_ok_and_invalid():
    secret = "app-secret"
    payload = b'{"entry":[]}'
    valid_signature = "sha256=" + hmac.new(
        secret.encode("utf-8"),
        payload,
        hashlib.sha256,
    ).hexdigest()

    assert has_valid_signature(payload, valid_signature, secret) is True
    assert has_valid_signature(payload, "sha256=invalid", secret) is False


def test_process_webhook_event_invalid_json(caplog):
    store = InMemoryIdempotencyStore()
    logger = logging.getLogger("tests.webhook.controller")

    with caplog.at_level(logging.WARNING):
        body, status = process_webhook_event(
            body=None,
            idempotency_store=store,
            ttl_seconds=300,
            logger=logger,
        )

    assert status == 400
    assert body == "invalid json"
    assert any("Webhook payload is not valid JSON" in record.getMessage() for record in caplog.records)


def test_whatsapp_message_from_payload_valid():
    payload = {
        "id": "wamid-123",
        "type": "text",
        "timestamp": "1710000000",
        "from": "5491112345678",
        "text": {"body": "hola"},
    }
    message = WhatsAppMessage.from_payload(payload)
    assert message is not None
    assert message.message_id == "wamid-123"
    assert message.message_type == "text"
    assert message.timestamp == "1710000000"
    assert message.sender == "5491112345678"
    assert message.text_body == "hola"


def test_whatsapp_message_from_payload_invalid_missing_id():
    payload = {
        "type": "text",
        "timestamp": "1710000000",
    }
    assert WhatsAppMessage.from_payload(payload) is None


def test_process_webhook_event_skips_malformed_message(caplog):
    store = InMemoryIdempotencyStore()
    logger = logging.getLogger("tests.webhook.controller.malformed")
    body = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {"type": "text", "timestamp": "1710000000"},
                            ]
                        }
                    }
                ]
            }
        ]
    }

    with caplog.at_level(logging.WARNING):
        response_body, status = process_webhook_event(
            body=body,
            idempotency_store=store,
            ttl_seconds=300,
            logger=logger,
        )

    assert status == 200
    assert response_body == "ok"
    assert any("Skipping malformed WhatsApp message payload" in record.getMessage() for record in caplog.records)
