from __future__ import annotations

import os

from flask import Blueprint, abort, current_app, request

from src.infrastructure.memory.idempotency_store_memory import InMemoryIdempotencyStore
from src.interface_adapters.controllers.webhook_controller import process_webhook_event
from src.use_cases.validate_signature import has_valid_signature
from src.use_cases.verify_webhook import verify_webhook_subscription

webhook_bp = Blueprint("webhook", __name__)

_idempotency_store = InMemoryIdempotencyStore()


@webhook_bp.get("/webhook")
def verify_webhook():
    verify_token = os.environ["VERIFY_TOKEN"]
    return verify_webhook_subscription(
        mode=request.args.get("hub.mode"),
        token=request.args.get("hub.verify_token"),
        challenge=request.args.get("hub.challenge"),
        verify_token=verify_token,
    )


@webhook_bp.post("/webhook")
def receive_webhook():
    app_secret = os.environ["APP_SECRET"]
    raw_body = request.get_data()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not has_valid_signature(raw_body=raw_body, received_signature=signature, app_secret=app_secret):
        abort(401)

    return process_webhook_event(
        body=request.get_json(silent=True),
        idempotency_store=_idempotency_store,
        ttl_seconds=current_app.config["WEBHOOK_IDEMPOTENCY_TTL_SECONDS"],
        logger=current_app.logger,
    )
