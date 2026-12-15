"""Property-based tests conftest."""

import pytest


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove EKKO_ENVIRONMENT so pydantic-settings uses class defaults."""
    monkeypatch.delenv("EKKO_ENVIRONMENT", raising=False)
