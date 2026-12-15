"""Clean Architecture gate: the import-linter contracts in ``.importlinter`` hold."""

from __future__ import annotations

from pathlib import Path

from importlinter.cli import lint_imports
import pytest

_IMPORTLINTER = Path(__file__).resolve().parents[2] / ".importlinter"


@pytest.mark.unit
def test_import_linter_contracts_hold() -> None:
    """Verify import-linter contracts hold."""
    assert lint_imports(config_filename=str(_IMPORTLINTER), no_cache=True) == 0
