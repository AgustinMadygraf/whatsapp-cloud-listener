"""
Path: src/infrastructure/flask/webhook_routes.py
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, request

from src.infrastructure.memory.idempotency_store_memory import InMemoryIdempotencyStore
from src.infrastructure.memory.received_messages_store_memory import InMemoryReceivedMessagesStore
from src.interface_adapters.controllers.webhook_controller import process_webhook_event
from src.use_cases.validate_signature import has_valid_signature
from src.use_cases.verify_webhook import verify_webhook_subscription

webhook_bp = Blueprint("webhook", __name__)

_idempotency_store = InMemoryIdempotencyStore()
_received_messages_store = InMemoryReceivedMessagesStore(max_items=500)


def _get_signature_failure_reason(signature: str) -> str:
    if not signature:
        return "missing_signature_header"
    if not signature.startswith("sha256="):
        return "invalid_signature_prefix"
    if len(signature) != len("sha256=") + 64:
        return "invalid_signature_length"
    return "signature_mismatch"


def _mask_phone(value: str | None) -> str | None:
    if value is None:
        return None
    if len(value) <= 4:
        return "*" * len(value)
    return f"{'*' * (len(value) - 4)}{value[-4:]}"


def _mask_text(value: str | None) -> str | None:
    if value is None:
        return None
    trimmed = value.strip()
    if not trimmed:
        return ""
    if len(trimmed) <= 8:
        return "*" * len(trimmed)
    return f"{trimmed[:4]}...{trimmed[-2:]}"


@webhook_bp.get("/webhook")
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    # Noise reduction: browsing /webhook without Meta verification query params is common.
    if mode is None and token is None and challenge is None:
        return "forbidden", 403

    verify_token = os.environ["VERIFY_TOKEN"]
    response_body, status = verify_webhook_subscription(
        mode=mode,
        token=token,
        challenge=challenge,
        verify_token=verify_token,
    )
    current_app.logger.info("Webhook verification result status=%s", status)
    return response_body, status


@webhook_bp.get("/health")
def health_check():
    return {"status": "ok"}, 200


@webhook_bp.get("/admin/messages")
def list_recent_messages():
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    include_sensitive = request.args.get("include_sensitive", "0") in {"1", "true", "yes", "on"}
    raw_limit = request.args.get("limit", "50")
    try:
        limit = int(raw_limit)
    except ValueError:
        limit = 50

    messages = _received_messages_store.list_recent(limit=limit)
    total_stored = _received_messages_store.count()
    safe_limit = max(1, min(limit, 500))
    items = [
        {
            "id": message.message_id,
            "type": message.message_type,
            "timestamp": message.timestamp,
            "from": message.sender if include_sensitive else _mask_phone(message.sender),
            "text": message.text_body if include_sensitive else _mask_text(message.text_body),
        }
        for message in messages
    ]
    current_app.logger.info(
        "[admin] messages request_id=%s limit=%s total_stored=%s returned=%s include_sensitive=%s",
        request_id,
        safe_limit,
        total_stored,
        len(items),
        include_sensitive,
    )
    return {
        "request_id": request_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "limit": safe_limit,
        "include_sensitive": include_sensitive,
        "total_stored": total_stored,
        "returned": len(items),
        "has_more": total_stored > len(items),
        "count": len(items),
        "items": items,
    }, 200


@webhook_bp.post("/webhook")
def receive_webhook():
    app_secret = os.environ["APP_SECRET"]
    raw_body = request.get_data()
    signature = request.headers.get("X-Hub-Signature-256", "")
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    is_startup_check = request.headers.get("X-Startup-Check") == "1"

    current_app.logger.info("Incoming webhook request body_bytes=%s", len(raw_body))

    if not has_valid_signature(raw_body=raw_body, received_signature=signature, app_secret=app_secret):
        message = (
            "Webhook signature validation failed request_id=%s reason=%s remote_addr=%s method=%s "
            "path=%s content_type=%s user_agent=%s body_bytes=%s "
            "signature_present=%s signature_len=%s startup_check=%s"
        )
        log_args = (
            request_id,
            _get_signature_failure_reason(signature),
            request.remote_addr,
            request.method,
            request.path,
            request.content_type,
            request.user_agent.string,
            len(raw_body),
            bool(signature),
            len(signature),
            is_startup_check,
        )
        if is_startup_check:
            current_app.logger.info(message, *log_args)
        else:
            current_app.logger.error(message, *log_args)
        abort(401)

    return process_webhook_event(
        body=request.get_json(silent=True),
        idempotency_store=_idempotency_store,
        ttl_seconds=current_app.config["WEBHOOK_IDEMPOTENCY_TTL_SECONDS"],
        logger=current_app.logger,
        received_messages_store=_received_messages_store,
    )
