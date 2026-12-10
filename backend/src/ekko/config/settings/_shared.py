"""Shared base settings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

from ekko import PACKAGE_ROOT

if TYPE_CHECKING:
    from pathlib import Path

# Source checkout: <repo>/backend/src/ekko; container image: /app/src/ekko.
APP_ROOT: Final[Path] = PACKAGE_ROOT.parent.parent
# Local development only; containers inject the same variables directly.
_ENV_FILES = (APP_ROOT.parent / ".env", APP_ROOT.parent / ".env.local")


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
