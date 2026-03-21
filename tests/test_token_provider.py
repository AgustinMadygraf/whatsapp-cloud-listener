import pytest

from src.infrastructure.settings.env_token_provider import EnvTokenProvider
from src.use_cases.errors import OutboundAuthError


def test_env_token_provider_returns_token(monkeypatch):
    monkeypatch.setenv("CLOUD_API_ACCESS_TOKEN", " cloud-token ")

    provider = EnvTokenProvider()

    assert provider.get_access_token() == "cloud-token"


def test_env_token_provider_raises_when_missing(monkeypatch):
    monkeypatch.delenv("CLOUD_API_ACCESS_TOKEN", raising=False)

    provider = EnvTokenProvider()

    with pytest.raises(OutboundAuthError) as exc:
        provider.get_access_token()
    assert "CLOUD_API_ACCESS_TOKEN" in str(exc.value)
