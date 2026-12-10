"""Integration test fixtures for infrastructure tests."""

from __future__ import annotations

import pytest


@pytest.fixture(scope="module", autouse=True)
def ensure_logs_dir() -> None:
    """Ensure logs directory exists for STT tests."""
    from ekko.config.base import get_config

    settings = get_config()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
