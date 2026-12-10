"""Tests for prompt catalog orchestration."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from ekko.application.services import PromptCatalogService
from ekko.core.enums import Prompt
from ekko.core.value_objects import ResolvedPrompt


@dataclass(frozen=True, kw_only=True, slots=True)
class _PromptClient:
    """Deterministic prompt client test double."""

    selector: str = "development"

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Build prompt content from its identifier."""
        return ResolvedPrompt(
            prompt=prompt, version="1", text=f"content:{prompt.value}"
        )


@pytest.mark.unit
def test_get_catalog_returns_every_active_prompt() -> None:
    """Expose all registered prompt templates in one catalog."""
    service = PromptCatalogService(prompt_client=_PromptClient())

    catalog = service.get_catalog()

    assert catalog.selector == "development"
    assert {prompt.key for prompt in catalog.prompts} == {
        prompt.value for prompt in Prompt
    }


@pytest.mark.unit
def test_get_catalog_omits_content_and_version_by_default() -> None:
    """Skip prompt resolution unless content is requested."""
    service = PromptCatalogService(prompt_client=_PromptClient())

    catalog = service.get_catalog()

    assert all(p.content is None and p.version is None for p in catalog.prompts)


@pytest.mark.unit
def test_get_catalog_includes_resolved_version_and_content() -> None:
    """Expose each prompt's resolved version alongside its template text."""
    service = PromptCatalogService(prompt_client=_PromptClient())

    catalog = service.get_catalog(include_content=True)

    entry = next(p for p in catalog.prompts if p.key == Prompt.SUMMARY_CHUNKS.value)
    assert entry.version == "1"
    assert entry.content == "content:summary_chunks"
