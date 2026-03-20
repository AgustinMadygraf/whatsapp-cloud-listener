"""
Path: src/interface_adapters/controllers/webhook_controller.py
"""

from __future__ import annotations

from typing import Any

from src.entities.whatsapp_message import WhatsAppMessage
from src.use_cases.ports.idempotency_store import IdempotencyStore
from src.use_cases.ports.logger_port import AppLogger


def process_webhook_event(
    body: dict[str, Any] | None,
    idempotency_store: IdempotencyStore,
    ttl_seconds: int,
    logger: AppLogger,
) -> tuple[str, int]:
    if body is None:
        logger.warning("Webhook payload is not valid JSON")
        return "invalid json", 400

    for entry in body.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                message = WhatsAppMessage.from_payload(msg)
                if message is None:
                    logger.warning("Skipping malformed WhatsApp message payload")
                    continue

                if idempotency_store.exists(message.message_id):
                    logger.info("Skipping duplicated WhatsApp message id=%s", message.message_id)
                    continue
                idempotency_store.mark_processed(message.message_id, ttl_seconds)
                logger.info(
                    "Incoming WhatsApp message id=%s type=%s timestamp=%s",
                    message.message_id,
                    message.message_type,
                    message.timestamp,
                )

    return "ok", 200
