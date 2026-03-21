from __future__ import annotations

import hashlib
import hmac
import json
import os

from flask import Flask

_STRICT_REQUIRED_ENV_VARS = ("VERIFY_TOKEN", "APP_SECRET")
_OUTBOUND_OPTIONAL_ENV_VARS = ("CLOUD_API_ACCESS_TOKEN", "WA_PHONE_NUMBER_ID")


def _build_signature(app_secret: str, payload: bytes) -> str:
    digest = hmac.new(app_secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _log_startup_ok(app: Flask, message: str) -> None:
    app.logger.info("[startup] %s", message)


def _startup_headers() -> dict[str, str]:
    return {"X-Startup-Check": "1"}


def _collect_missing_env_vars(names: tuple[str, ...]) -> list[str]:
    return [name for name in names if not os.getenv(name)]


def run_startup_webhook_checks(app: Flask) -> None:
    missing_vars = _collect_missing_env_vars(_STRICT_REQUIRED_ENV_VARS)
    if missing_vars:
        missing = ", ".join(missing_vars)
        raise RuntimeError(
            f"Startup check cannot run: missing required env vars: {missing}. "
            "Set them before running `python run.py`."
        )

    optional_missing = _collect_missing_env_vars(_OUTBOUND_OPTIONAL_ENV_VARS)
    if optional_missing:
        app.logger.warning(
            "[startup] missing optional outbound env vars: %s. "
            "Webhook listener can run, but sending messages to WhatsApp Cloud API will fail until they are set.",
            ", ".join(optional_missing),
        )

    verify_token = os.environ["VERIFY_TOKEN"]
    app_secret = os.environ["APP_SECRET"]
    assert verify_token is not None
    assert app_secret is not None
    challenge = "startup-check"

    with app.test_client() as client:
        valid_get = client.get(
            "/webhook",
            query_string={
                "hub.mode": "subscribe",
                "hub.verify_token": verify_token,
                "hub.challenge": challenge,
            },
        )
        if valid_get.status_code != 200 or valid_get.data.decode("utf-8") != challenge:
            raise RuntimeError("Startup check failed: GET /webhook with valid token")
        _log_startup_ok(app, "GET /webhook valid token")

        invalid_get = client.get(
            "/webhook",
            query_string={
                "hub.mode": "subscribe",
                "hub.verify_token": "__invalid__",
                "hub.challenge": challenge,
            },
        )
        if invalid_get.status_code != 403:
            raise RuntimeError("Startup check failed: GET /webhook with invalid token")
        _log_startup_ok(app, "GET /webhook invalid token")

        invalid_post = client.post(
            "/webhook",
            data=b'{"entry":[]}',
            headers={"X-Hub-Signature-256": "sha256=invalid", **_startup_headers()},
            content_type="application/json",
        )
        if invalid_post.status_code != 401:
            raise RuntimeError("Startup check failed: POST /webhook invalid signature")
        _log_startup_ok(app, "POST /webhook invalid signature")

        valid_payload = {"entry": []}
        raw_payload = json.dumps(valid_payload).encode("utf-8")
        valid_signature = _build_signature(app_secret, raw_payload)
        valid_post = client.post(
            "/webhook",
            data=raw_payload,
            headers={"X-Hub-Signature-256": valid_signature, **_startup_headers()},
            content_type="application/json",
        )
        if valid_post.status_code != 200:
            raise RuntimeError("Startup check failed: POST /webhook valid signature")
        _log_startup_ok(app, "POST /webhook valid signature")
