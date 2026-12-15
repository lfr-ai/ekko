"""Prompt catalog DTOs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True, slots=True)
class PromptDTO:
    """Prompt catalog entry; version and content are set only when resolved."""

    key: str
    version: str | None = None
    content: str | None = None


@dataclass(frozen=True, kw_only=True, slots=True)
class PromptCatalogDTO:
    """Active prompt catalog."""

    selector: str
    prompts: tuple[PromptDTO, ...]
