"""Application service for browsing the active prompt catalog."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from ekko.application.dtos import PromptCatalogDTO, PromptDTO
from ekko.core.enums import Prompt

if TYPE_CHECKING:
    from ekko.core.ports import PromptPort


@final
@dataclass(frozen=True, kw_only=True, slots=True)
class PromptCatalogService:
    """Expose active prompt templates as one read-only catalog."""

    prompt_client: PromptPort

    def get_catalog(self) -> PromptCatalogDTO:
        """Build the active prompt catalog."""
        prompts = tuple(PromptDTO(key=prompt.value) for prompt in Prompt)
        return PromptCatalogDTO(selector=self.prompt_client.selector, prompts=prompts)

    def get_content(self, key: str) -> str:
        """Load one prompt template by catalog key."""
        return self.prompt_client.resolve(Prompt(key)).text
