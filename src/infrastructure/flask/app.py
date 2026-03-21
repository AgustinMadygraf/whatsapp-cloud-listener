"""
Path: src/infrastructure/flask/app.py
"""

from __future__ import annotations

from flask import Flask

from src.infrastructure.flask.webhook_routes import webhook_bp
from src.infrastructure.memory.rate_limiter_memory import InMemoryRateLimiter
from src.interface_adapters.gateways.openclaw_agent_hook_gateway import OpenClawAgentHookGateway
from src.interface_adapters.gateways.whatsapp_cloud_api_gateway import WhatsAppCloudApiGateway
from src.infrastructure.settings.env_token_provider import EnvTokenProvider
from src.infrastructure.settings.outbound_metrics import OutboundMetrics
from src.infrastructure.settings.config import (
    get_admin_rate_limit_per_minute,
    get_admin_api_token,
    get_app_secret,
    get_idempotency_ttl_seconds,
    get_log_level,
    get_openclaw_agent_hook_agent_id,
    get_openclaw_agent_hook_timeout_seconds,
    get_openclaw_agent_hook_token,
    get_openclaw_agent_hook_url,
    get_openclaw_reply_token,
    get_verify_token,
    get_wa_phone_number_id,
    get_webhook_get_rate_limit_per_minute,
    get_webhook_post_rate_limit_per_minute,
    get_whatsapp_cloud_api_timeout_seconds,
    is_admin_include_sensitive_enabled,
    is_admin_messages_auth_required,
    is_admin_messages_local_only,
    is_openclaw_agent_hook_enabled,
    is_openclaw_reply_enabled,
)
from src.infrastructure.settings.logger import configure_logger


def create_app() -> Flask:
    verify_token = get_verify_token()
    app_secret = get_app_secret()
    if not verify_token:
        raise RuntimeError("Missing VERIFY_TOKEN")
    if not app_secret:
        raise RuntimeError("Missing APP_SECRET")

    admin_api_token = get_admin_api_token()
    outbound_metrics = OutboundMetrics()
    rate_limiter = InMemoryRateLimiter(window_seconds=60)
    openclaw_forwarder = None
    whatsapp_gateway = None
    whatsapp_token_provider = None
    openclaw_reply_enabled = is_openclaw_reply_enabled()
    if is_openclaw_agent_hook_enabled():
        hook_url = get_openclaw_agent_hook_url()
        hook_token = get_openclaw_agent_hook_token()
        if not hook_url:
            raise RuntimeError("OPENCLAW_AGENT_HOOK_ENABLED=true requires OPENCLAW_AGENT_HOOK_URL")
        if not hook_token:
            raise RuntimeError("OPENCLAW_AGENT_HOOK_ENABLED=true requires OPENCLAW_AGENT_HOOK_TOKEN")
        openclaw_forwarder = OpenClawAgentHookGateway(
            hook_url=hook_url,
            token=hook_token,
            timeout_seconds=get_openclaw_agent_hook_timeout_seconds(),
            agent_id=get_openclaw_agent_hook_agent_id(),
        )
    if openclaw_reply_enabled:
        reply_token = get_openclaw_reply_token()
        if not reply_token:
            raise RuntimeError("OPENCLAW_REPLY_ENABLED=true requires OPENCLAW_REPLY_TOKEN")
        phone_number_id = get_wa_phone_number_id().strip()
        if not phone_number_id:
            raise RuntimeError("OPENCLAW_REPLY_ENABLED=true requires WA_PHONE_NUMBER_ID")
        token_provider = EnvTokenProvider()
        token_provider.get_access_token()
        whatsapp_token_provider = token_provider
        whatsapp_gateway = WhatsAppCloudApiGateway(
            token_provider=token_provider,
            phone_number_id=phone_number_id,
            timeout_seconds=get_whatsapp_cloud_api_timeout_seconds(),
        )

    app = Flask(__name__)
    configure_logger(app.logger, level=get_log_level())
    app.config["WEBHOOK_IDEMPOTENCY_TTL_SECONDS"] = get_idempotency_ttl_seconds()
    app.config["VERIFY_TOKEN"] = verify_token
    app.config["APP_SECRET"] = app_secret
    app.config["ADMIN_API_TOKEN"] = admin_api_token
    app.config["ADMIN_MESSAGES_ALLOW_SENSITIVE"] = is_admin_include_sensitive_enabled()
    app.config["ADMIN_MESSAGES_LOCAL_ONLY"] = is_admin_messages_local_only()
    app.config["ADMIN_MESSAGES_REQUIRE_AUTH"] = is_admin_messages_auth_required()
    app.config["WEBHOOK_POST_RATE_LIMIT_PER_MINUTE"] = get_webhook_post_rate_limit_per_minute()
    app.config["WEBHOOK_GET_RATE_LIMIT_PER_MINUTE"] = get_webhook_get_rate_limit_per_minute()
    app.config["ADMIN_RATE_LIMIT_PER_MINUTE"] = get_admin_rate_limit_per_minute()
    app.config["RATE_LIMITER"] = rate_limiter
    app.config["OPENCLAW_AGENT_HOOK_FORWARDER"] = openclaw_forwarder
    app.config["OPENCLAW_REPLY_ENABLED"] = openclaw_reply_enabled
    app.config["OPENCLAW_REPLY_TOKEN"] = get_openclaw_reply_token()
    app.config["WHATSAPP_GATEWAY"] = whatsapp_gateway
    app.config["WHATSAPP_TOKEN_PROVIDER"] = whatsapp_token_provider
    app.config["OUTBOUND_METRICS"] = outbound_metrics
    app.register_blueprint(webhook_bp)
    return app
