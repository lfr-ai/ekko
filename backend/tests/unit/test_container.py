"""Tests for the DI container."""

from ekko.composition.container import Container
from ekko.config.base import AppConfig


class TestContainer:
    def test_settings_are_injected_unchanged(self) -> None:
        settings = AppConfig(_env_file=None)
        container = Container(settings=settings)
        assert container.settings is settings
