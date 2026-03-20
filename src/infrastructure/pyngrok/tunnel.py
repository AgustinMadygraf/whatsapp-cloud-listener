from __future__ import annotations

from src.infrastructure.settings.config import (
    get_ngrok_authtoken,
    get_ngrok_subdomain,
    is_ngrok_enabled,
)
from src.use_cases.ports.logger_port import AppLogger


def start_ngrok_tunnel_if_enabled(port: int, logger: AppLogger) -> str | None:
    if not is_ngrok_enabled():
        logger.info("Ngrok tunnel disabled by configuration")
        return None

    subdomain = get_ngrok_subdomain()
    if not subdomain:
        raise RuntimeError("Ngrok is enabled in config.py but NGROK_SUBDOMAIN is missing")

    try:
        from pyngrok import ngrok
    except ImportError as exc:
        raise RuntimeError(
            "Ngrok tunnel enabled but pyngrok is not installed. Run `pip install -r requirements.txt`."
        ) from exc

    authtoken = get_ngrok_authtoken()
    if authtoken:
        ngrok.set_auth_token(authtoken)

    connect_kwargs = {"addr": port, "proto": "http"}
    # Accept either reserved subdomain label (e.g. "my-webhook") or full domain (e.g. "my-webhook.ngrok-free.app")
    if "." in subdomain:
        connect_kwargs["domain"] = subdomain
    else:
        connect_kwargs["subdomain"] = subdomain

    tunnel = ngrok.connect(**connect_kwargs)
    public_url = tunnel.public_url
    logger.info("Ngrok tunnel started url=%s", public_url)
    logger.info("Webhook callback URL: %s/webhook", public_url)
    return public_url
