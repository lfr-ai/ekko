"""Performance regression tests."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

import ekko.config.settings
import ekko.core.enums

if TYPE_CHECKING:
    from types import ModuleType

    from pytest_benchmark.fixture import BenchmarkFixture


class TestImportPerformance:
    """Performance regression tests for import speed."""

    def test_settings_import_fast(self, benchmark: BenchmarkFixture) -> None:
        """Settings module should import within a reasonable time."""

        def import_settings() -> ModuleType:
            return importlib.reload(ekko.config.settings)

        assert benchmark(import_settings) is ekko.config.settings

    def test_enums_import_fast(self, benchmark: BenchmarkFixture) -> None:
        """Enums module should import within a reasonable time."""

        def import_enums() -> ModuleType:
            return importlib.reload(ekko.core.enums)

        assert benchmark(import_enums) is ekko.core.enums
