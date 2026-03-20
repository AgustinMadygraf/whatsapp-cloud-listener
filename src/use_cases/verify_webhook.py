"""
Path: src/use_cases/verify_webhook.py
"""

from __future__ import annotations

from typing import Tuple


def verify_webhook_subscription(
    mode: str | None,
    token: str | None,
    challenge: str | None,
    verify_token: str,
) -> Tuple[str, int]:
    if mode == "subscribe" and token == verify_token and challenge is not None:
        return challenge, 200
    return "forbidden", 403
