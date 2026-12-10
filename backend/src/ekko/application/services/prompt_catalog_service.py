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

    def get_catalog(self, *, include_content: bool = False) -> PromptCatalogDTO:
        """Build the active prompt catalog.

        Args:
            include_content (bool): Resolve each prompt and include its version and text.

        Returns:
            PromptCatalogDTO: Source selector and one entry per registered prompt.

        Raises:
            PromptError: A prompt cannot be resolved when content is requested.
        """
        prompts = tuple(
            self._entry(prompt, include_content=include_content) for prompt in Prompt
        )
        return PromptCatalogDTO(selector=self.prompt_client.selector, prompts=prompts)

    def _entry(self, prompt: Prompt, *, include_content: bool) -> PromptDTO:
        if not include_content:
            return PromptDTO(key=prompt.value)
        resolved = self.prompt_client.resolve(prompt)
        return PromptDTO(
            key=prompt.value, version=resolved.version, content=resolved.text
        )
