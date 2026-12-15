"""Prompt catalog REST endpoint schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PromptItem(BaseModel):
    """Catalog prompt entry."""

    model_config = ConfigDict(frozen=True)

    key: str = Field(description="Prompt catalog key")
    version: str | None = Field(
        default=None,
        description="Resolved prompt version (Langfuse version or local checksum; included with content)",
    )
    content: str | None = Field(
        default=None, description="Prompt template content (included if requested)"
    )


class PromptsResponse(BaseModel):
    """List of prompts from the active catalog."""

    model_config = ConfigDict(frozen=True)

    selector: str = Field(description="Prompt source selector (e.g., 'filesystem')")
    prompts: list[PromptItem] = Field(description="Available prompts in the catalog")
