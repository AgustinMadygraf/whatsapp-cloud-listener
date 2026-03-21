"""
Path: src/infrastructure/flask/webhook_routes.py
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from hmac import compare_digest

from flask import Blueprint, abort, current_app, request

from src.infrastructure.memory.idempotency_store_memory import InMemoryIdempotencyStore
from src.infrastructure.memory.received_messages_store_memory import InMemoryReceivedMessagesStore
from src.infrastructure.settings.outbound_metrics import OutboundMetrics
from src.interface_adapters.controllers.webhook_controller import process_webhook_event
from src.use_cases.errors import ExpiredAccessTokenError, OutboundAuthError, OutboundProviderError
from src.use_cases.send_whatsapp_message import send_whatsapp_text_message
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


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _outbound_metrics() -> OutboundMetrics | None:
    metrics = current_app.config.get("OUTBOUND_METRICS")
    if isinstance(metrics, OutboundMetrics):
        return metrics
    return None


def _classify_provider_failure(exc: OutboundProviderError) -> str:
    if isinstance(exc, ExpiredAccessTokenError):
        return "token_expired"
    if exc.http_status is not None and 400 <= exc.http_status < 500:
        return "provider_4xx"
    if exc.http_status is not None and exc.http_status >= 500:
        return "provider_5xx"
    return "network"


def _enforce_rate_limit(route_key: str, limit_per_minute: int, request_id: str) -> None:
    limiter = current_app.config.get("RATE_LIMITER")
    if limiter is None:
        return
    remote_addr = request.remote_addr or "unknown"
    key = f"{route_key}:{remote_addr}"
    if not limiter.is_allowed(key=key, limit=limit_per_minute):
        current_app.logger.warning(
            "[ratelimit] request_id=%s route=%s remote_addr=%s limit_per_minute=%s",
            request_id,
            route_key,
            remote_addr,
            limit_per_minute,
        )
        abort(429)


def _extract_admin_token() -> str:
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return request.headers.get("X-Admin-Token", "").strip()


def _extract_openclaw_reply_token() -> str:
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return request.headers.get("X-OpenClaw-Reply-Token", "").strip()


def _is_loopback_address(remote_addr: str | None) -> bool:
    if remote_addr is None:
        return False
    return remote_addr in {"127.0.0.1", "::1"}


def _enforce_admin_network_policy(request_id: str) -> None:
    local_only = bool(current_app.config.get("ADMIN_MESSAGES_LOCAL_ONLY", True))
    remote_addr = request.remote_addr
    if local_only and not _is_loopback_address(remote_addr):
        current_app.logger.warning(
            "[admin] request_id=%s rejected by network policy local_only=%s remote_addr=%s",
            request_id,
            local_only,
            remote_addr,
        )
        abort(403)


def _authorize_admin_request(request_id: str) -> None:
    require_auth = bool(current_app.config.get("ADMIN_MESSAGES_REQUIRE_AUTH", True))
    if not require_auth:
        return

    expected_token = str(current_app.config.get("ADMIN_API_TOKEN", "")).strip()
    presented_token = _extract_admin_token()

    if not expected_token:
        current_app.logger.error("[admin] request_id=%s admin access misconfigured: missing ADMIN_API_TOKEN", request_id)
        abort(403)

    if not presented_token:
        current_app.logger.warning("[admin] request_id=%s missing admin credentials", request_id)
        abort(401)

    if not compare_digest(presented_token, expected_token):
        current_app.logger.warning("[admin] request_id=%s invalid admin credentials", request_id)
        abort(403)


def _authorize_openclaw_reply_request(request_id: str) -> None:
    if not bool(current_app.config.get("OPENCLAW_REPLY_ENABLED", False)):
        abort(404)

    expected_token = str(current_app.config.get("OPENCLAW_REPLY_TOKEN", "")).strip()
    presented_token = _extract_openclaw_reply_token()

    if not expected_token:
        current_app.logger.error("[openclaw-reply] request_id=%s missing OPENCLAW_REPLY_TOKEN", request_id)
        abort(403)

    if not presented_token:
        current_app.logger.warning("[openclaw-reply] request_id=%s missing credentials", request_id)
        abort(401)

    if not compare_digest(presented_token, expected_token):
        current_app.logger.warning("[openclaw-reply] request_id=%s invalid credentials", request_id)
        abort(403)


@webhook_bp.get("/webhook")
def verify_webhook():
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    _enforce_rate_limit(
        route_key="GET:/webhook",
        limit_per_minute=int(current_app.config.get("WEBHOOK_GET_RATE_LIMIT_PER_MINUTE", 60)),
        request_id=request_id,
    )
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    # Noise reduction: browsing /webhook without Meta verification query params is common.
    if mode is None and token is None and challenge is None:
        return "forbidden", 403

    verify_token = str(current_app.config.get("VERIFY_TOKEN", "")).strip()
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


@webhook_bp.get("/health/outbound")
def health_outbound_check():
    reply_enabled = bool(current_app.config.get("OPENCLAW_REPLY_ENABLED", False))
    gateway = current_app.config.get("WHATSAPP_GATEWAY")
    token_provider = current_app.config.get("WHATSAPP_TOKEN_PROVIDER")
    metrics = _outbound_metrics()
    metrics_snapshot = metrics.snapshot() if metrics is not None else {}

    if not reply_enabled:
        return {
            "status": "disabled",
            "outbound_enabled": False,
            "checks": {"reply_enabled": False},
            "metrics": metrics_snapshot,
        }, 200

    if gateway is None:
        return {
            "status": "fail",
            "outbound_enabled": True,
            "checks": {"gateway_ready": False},
            "metrics": metrics_snapshot,
            "error_code": "WHATSAPP_GATEWAY_UNAVAILABLE",
        }, 503

    if token_provider is None:
        return {
            "status": "fail",
            "outbound_enabled": True,
            "checks": {"token_provider_ready": False},
            "metrics": metrics_snapshot,
            "error_code": "WHATSAPP_TOKEN_PROVIDER_UNAVAILABLE",
        }, 503

    try:
        access_token = token_provider.get_access_token()
    except OutboundAuthError as exc:
        return {
            "status": "fail",
            "outbound_enabled": True,
            "checks": {"token_present": False},
            "metrics": metrics_snapshot,
            "error_code": "WHATSAPP_TOKEN_INVALID",
            "error": str(exc),
        }, 503

    return {
        "status": "ok",
        "outbound_enabled": True,
        "checks": {
            "reply_enabled": True,
            "gateway_ready": True,
            "token_provider_ready": True,
            "token_present": bool(access_token.strip()),
        },
        "metrics": metrics_snapshot,
    }, 200


@webhook_bp.get("/admin/messages")
def list_recent_messages():
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    _enforce_rate_limit(
        route_key="GET:/admin/messages",
        limit_per_minute=int(current_app.config.get("ADMIN_RATE_LIMIT_PER_MINUTE", 30)),
        request_id=request_id,
    )
    _enforce_admin_network_policy(request_id=request_id)
    _authorize_admin_request(request_id=request_id)

    requested_sensitive = _is_truthy(request.args.get("include_sensitive", "0"))
    include_sensitive_enabled = bool(current_app.config.get("ADMIN_MESSAGES_ALLOW_SENSITIVE", False))
    include_sensitive = requested_sensitive and include_sensitive_enabled

    raw_limit = request.args.get("limit", "50")
    try:
        limit = int(raw_limit)
    except ValueError:
        limit = 50

    safe_limit = max(1, min(limit, 500))
    messages = _received_messages_store.list_recent(limit=safe_limit)
    total_stored = _received_messages_store.count()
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
        "[admin] messages request_id=%s limit=%s total_stored=%s returned=%s include_sensitive=%s sensitive_allowed=%s",
        request_id,
        safe_limit,
        total_stored,
        len(items),
        include_sensitive,
        include_sensitive_enabled,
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


@webhook_bp.get("/admin/metrics")
def get_admin_metrics():
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    _enforce_admin_network_policy(request_id=request_id)
    _authorize_admin_request(request_id=request_id)

    metrics = _outbound_metrics()
    outbound = metrics.snapshot() if metrics is not None else {}
    total_stored = _received_messages_store.count()

    current_app.logger.info(
        "[admin] metrics request_id=%s outbound_keys=%s total_stored=%s",
        request_id,
        len(outbound),
        total_stored,
    )
    return {
        "request_id": request_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "outbound_metrics": outbound,
        "received_messages_total_stored": total_stored,
    }, 200


@webhook_bp.post("/openclaw/reply")
def send_openclaw_reply():
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    _authorize_openclaw_reply_request(request_id=request_id)

    body = request.get_json(silent=True)
    if body is None:
        current_app.logger.warning("[openclaw-reply] request_id=%s invalid json", request_id)
        return {"error": "invalid json"}, 400

    to = body.get("to")
    text = body.get("text")
    if not isinstance(to, str) or not isinstance(text, str):
        current_app.logger.warning("[openclaw-reply] request_id=%s missing to/text", request_id)
        return {"error": "to and text are required"}, 400

    gateway = current_app.config.get("WHATSAPP_GATEWAY")
    if gateway is None:
        current_app.logger.error("[openclaw-reply] request_id=%s WhatsApp gateway unavailable", request_id)
        abort(503)

    try:
        message_id = send_whatsapp_text_message(gateway=gateway, to=to, text=text)
    except ValueError as exc:
        current_app.logger.warning("[openclaw-reply] request_id=%s invalid payload: %s", request_id, exc)
        return {"error": str(exc)}, 400
    except ExpiredAccessTokenError as exc:
        metrics = _outbound_metrics()
        if metrics is not None:
            metrics.increment_failure("token_expired")
        current_app.logger.error(
            "[openclaw-reply] request_id=%s provider=%s reason=token_expired http_status=%s meta_code=%s meta_subcode=%s send failed: %s",
            request_id,
            exc.provider,
            exc.http_status,
            exc.meta_code,
            exc.meta_subcode,
            exc,
        )
        return {
            "error": str(exc),
            "error_code": "WHATSAPP_TOKEN_EXPIRED",
            "request_id": request_id,
        }, 503
    except OutboundProviderError as exc:
        reason = _classify_provider_failure(exc)
        metrics = _outbound_metrics()
        if metrics is not None:
            metrics.increment_failure(reason)
        current_app.logger.error(
            "[openclaw-reply] request_id=%s provider=%s reason=%s http_status=%s meta_code=%s meta_subcode=%s send failed: %s",
            request_id,
            exc.provider,
            reason,
            exc.http_status,
            exc.meta_code,
            exc.meta_subcode,
            exc,
        )
        return {
            "error": str(exc),
            "error_code": "WHATSAPP_PROVIDER_ERROR",
            "reason": reason,
            "request_id": request_id,
        }, 502

    metrics = _outbound_metrics()
    if metrics is not None:
        metrics.increment_sent()
    current_app.logger.info(
        "[openclaw-reply] request_id=%s sent reply to=%s message_id=%s",
        request_id,
        _mask_phone(to.strip()),
        message_id,
    )
    return {
        "status": "sent",
        "request_id": request_id,
        "message_id": message_id,
    }, 200


@webhook_bp.post("/webhook")
def receive_webhook():
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    _enforce_rate_limit(
        route_key="POST:/webhook",
        limit_per_minute=int(current_app.config.get("WEBHOOK_POST_RATE_LIMIT_PER_MINUTE", 120)),
        request_id=request_id,
    )
    app_secret = str(current_app.config.get("APP_SECRET", "")).strip()
    raw_body = request.get_data()
    signature = request.headers.get("X-Hub-Signature-256", "")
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
        message_forwarder=current_app.config.get("OPENCLAW_AGENT_HOOK_FORWARDER"),
    )
