"""应用配置测试。"""

import pytest

from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

from boagent.core.config.settings import Settings


def test_debug_defaults_to_false() -> None:
    settings = Settings(
        database_url='sqlite://',
        redis_url='redis://localhost',
        jwt_secret='secret',
        crypto_key='key',
    )

    assert settings.debug is False


def test_debug_can_be_enabled_by_environment(monkeypatch) -> None:
    monkeypatch.setenv('DEBUG', 'true')

    settings = Settings(
        database_url='sqlite://',
        redis_url='redis://localhost',
        jwt_secret='secret',
        crypto_key='key',
    )

    assert settings.debug is True
