"""
Path: src/interface_adapters/controllers/webhook_controller.py
"""

from __future__ import annotations

from typing import Any

from src.entities.whatsapp_message import WhatsAppMessage
from src.use_cases.ports.idempotency_store import IdempotencyStore
from src.use_cases.ports.logger_port import AppLogger
from src.use_cases.ports.message_forwarder import MessageForwarder
from src.use_cases.ports.received_messages_store import ReceivedMessagesStore


def process_webhook_event(
    body: dict[str, Any] | None,
    idempotency_store: IdempotencyStore,
    ttl_seconds: int,
    logger: AppLogger,
    received_messages_store: ReceivedMessagesStore | None = None,
    message_forwarder: MessageForwarder | None = None,
) -> tuple[str, int]:
    if body is None:
        logger.warning("Webhook payload is not valid JSON")
        return "invalid json", 400

    entries = body.get("entry", [])
    processed_messages = 0
    duplicate_messages = 0
    malformed_messages = 0
    forwarded_messages = 0
    forward_failures = 0
    for entry in entries:
        changes = entry.get("changes", [])
        for change in changes:
            value = change.get("value", {})
            messages = value.get("messages", [])
            for msg in messages:
                message = WhatsAppMessage.from_payload(msg)
                if message is None:
                    logger.warning("Skipping malformed WhatsApp message payload")
                    malformed_messages += 1
                    continue

                if idempotency_store.exists(message.message_id):
                    logger.info("Skipping duplicated WhatsApp message id=%s", message.message_id)
                    duplicate_messages += 1
                    continue
                idempotency_store.mark_processed(message.message_id, ttl_seconds)
                logger.info(
                    "Incoming WhatsApp message id=%s type=%s timestamp=%s",
                    message.message_id,
                    message.message_type,
                    message.timestamp,
                )
                if received_messages_store is not None:
                    received_messages_store.add(message)
                if message_forwarder is not None:
                    try:
                        message_forwarder.forward_whatsapp_message(message)
                        forwarded_messages += 1
                    except Exception:
                        logger.exception("Failed to forward message id=%s to OpenClaw hook", message.message_id)
                        forward_failures += 1
                processed_messages += 1

    logger.info(
        "Webhook processed summary processed=%s duplicates=%s malformed=%s forwarded=%s forward_failures=%s",
        processed_messages,
        duplicate_messages,
        malformed_messages,
        forwarded_messages,
        forward_failures,
    )

    return "ok", 200
