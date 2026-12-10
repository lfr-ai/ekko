"""Integration conftest — app and client fixtures."""

from __future__ import annotations

from collections.abc import Generator
import os
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

    from ekko.config.base import AppConfig


@pytest.fixture(autouse=True)
def _integration_environment() -> Generator[None]:
    """Force deterministic settings for integration test execution."""
    from ekko.config.base import get_config

    previous_environment = os.environ.get("EKKO_ENVIRONMENT")
    previous_disable_audio = os.environ.get("EKKO_AUDIO__DISABLED")
    os.environ["EKKO_ENVIRONMENT"] = "test"
    os.environ["EKKO_AUDIO__DISABLED"] = "true"
    get_config.cache_clear()

    yield

    get_config.cache_clear()
    if previous_environment is None:
        os.environ.pop("EKKO_ENVIRONMENT", None)
    else:
        os.environ["EKKO_ENVIRONMENT"] = previous_environment
    if previous_disable_audio is None:
        os.environ.pop("EKKO_AUDIO__DISABLED", None)
    else:
        os.environ["EKKO_AUDIO__DISABLED"] = previous_disable_audio


@pytest.fixture
def integration_settings() -> AppConfig:
    """Settings configured for integration testing."""
    from ekko.config.base import AppConfig
    from ekko.config.enums import Environment
    from ekko.config.settings.audio import AudioSettings
    from ekko.config.settings.speech import SpeechSettings

    return AppConfig(
        environment=Environment.TEST,
        audio=AudioSettings(disabled=True),
        speech=SpeechSettings(key=None),
        _env_file=None,
    )


@pytest.fixture
def integration_app() -> object:  # type: ignore[name-defined]
    """Create an app instance configured for integration API tests."""
    from ekko.composition import create_app

    return create_app()


@pytest.fixture
def integration_client(integration_app: object) -> TestClient:  # type: ignore[name-defined]
    """Create test client that runs app lifespan handlers."""
    from fastapi.testclient import TestClient

    with TestClient(integration_app, raise_server_exceptions=False) as client:
        yield client
