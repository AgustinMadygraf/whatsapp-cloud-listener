"""
Path: src/use_cases/errors.py
"""

from __future__ import annotations


class OutboundProviderError(RuntimeError):
    """Base error for outbound provider failures."""

    def __init__(
        self,
        message: str,
        *,
        provider: str = "unknown",
        http_status: int | None = None,
        meta_code: int | None = None,
        meta_subcode: int | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.http_status = http_status
        self.meta_code = meta_code
        self.meta_subcode = meta_subcode


class ExpiredAccessTokenError(OutboundProviderError):
    """Raised when the outbound access token is expired."""


class TemporaryProviderError(OutboundProviderError):
    """Raised for retryable or generic provider failures."""


class OutboundAuthError(OutboundProviderError):
    """Raised for outbound authentication/authorization failures."""
