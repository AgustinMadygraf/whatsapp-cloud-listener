"""
Path: src/use_cases/validate_signature.py
"""

from __future__ import annotations

import hashlib
import hmac


def has_valid_signature(raw_body: bytes, received_signature: str, app_secret: str) -> bool:
    expected_signature = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(received_signature, expected_signature)
