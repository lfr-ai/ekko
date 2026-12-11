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

# Deterministic test environment; tests never write to the developer's log file.
_TEST_ENVIRONMENT = {
    "EKKO_ENVIRONMENT": "test",
    "EKKO_AUDIO__DISABLED": "true",
    "EKKO_LOG_TO_FILE": "false",
}
for _name, _value in _TEST_ENVIRONMENT.items():
    os.environ.setdefault(_name, _value)


@pytest.fixture(scope="session", autouse=True)
def _test_environment() -> Generator[None]:
    """Force the deterministic test environment for the whole session."""
    from ekko.config.base import get_config

    with pytest.MonkeyPatch.context() as session_patch:
        for name, value in _TEST_ENVIRONMENT.items():
            session_patch.setenv(name, value)
        get_config.cache_clear()
        yield
    get_config.cache_clear()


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
