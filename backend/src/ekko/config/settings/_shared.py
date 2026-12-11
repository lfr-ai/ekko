"""Shared base settings."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Final

from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

from ekko import APP_NAME, PACKAGE_ROOT

# Source checkout: <repo>/backend/src/ekko; container image: /app/src/ekko.
_APP_ROOT = PACKAGE_ROOT.parent.parent
# The executable unpacks into a per-run temp directory, so it keeps logs in the
# per-user app data folder and reads configuration from the process environment only.
_IS_FROZEN = getattr(sys, "frozen", False)
_USER_DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP_NAME

DEFAULT_LOGS_DIR: Final[Path] = (
    _USER_DATA_DIR / "logs" if _IS_FROZEN else _APP_ROOT / "logs"
)
# Local development only; containers inject the same variables directly.
_ENV_FILES = (
    () if _IS_FROZEN else (_APP_ROOT.parent / ".env", _APP_ROOT.parent / ".env.local")
)


class ConfiguredSettings(BaseSettings):
    """Shared base for the top-level configuration sourced from the environment."""

    model_config = SettingsConfigDict(
        env_prefix="EKKO_",
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        env_nested_delimiter="__",
        extra="forbid",
        frozen=True,
    )


class NestedSettings(BaseModel):
    """Shared base for settings facets composed as nested fields."""

    model_config = ConfigDict(extra="forbid", frozen=True)
