"""
Path: src/infrastructure/settings/env_token_provider.py
"""

from __future__ import annotations

from src.infrastructure.settings.config import get_cloud_api_access_token
from src.use_cases.errors import OutboundAuthError
from src.use_cases.ports.token_provider import TokenProvider


class EnvTokenProvider(TokenProvider):
    def get_access_token(self) -> str:
        token = get_cloud_api_access_token().strip()
        if not token:
            raise OutboundAuthError("Missing CLOUD_API_ACCESS_TOKEN")
        return token
