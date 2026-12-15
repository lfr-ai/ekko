"""Tests for the DI container."""

from ekko.composition.container import Container
from ekko.config.base import AppConfig


class TestContainer:
    """Test dependency injection container."""

    def test_settings_are_injected_unchanged(self) -> None:
        """Container injects settings unchanged."""
        settings = AppConfig(_env_file=None)
        container = Container(settings=settings)
        assert container.settings is settings
