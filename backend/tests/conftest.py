"""Root test configuration for backend tests.

Sets up environment for all backend test sessions and provides shared fixtures
for unit, integration, property, performance, and e2e tests.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Generator

    from ekko.config.base import AppConfig

# Force deterministic test environment
os.environ.setdefault("EKKO_ENVIRONMENT", "test")
os.environ.setdefault("EKKO_AUDIO__DISABLED", "true")


@pytest.fixture(scope="session", autouse=True)
def _test_environment() -> Generator[None]:
    """Force deterministic environment for all tests."""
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


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Generator[None]:
    """Clear settings cache between tests for deterministic behavior."""
    from ekko.config.base import get_config

    get_config.cache_clear()
    yield
    get_config.cache_clear()


@pytest.fixture
def settings() -> AppConfig:
    """Provide a fresh test settings instance."""
    from ekko.config.base import AppConfig
    from ekko.config.enums import Environment

    return AppConfig(environment=Environment.TEST, _env_file=None)
