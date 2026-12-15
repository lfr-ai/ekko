"""Summarization request/response schemas with optional format template."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SummarizeRequest(BaseModel):
    """Text chunks submitted for summarization with optional format template."""

    model_config = ConfigDict(frozen=True)

    chunks: list[str] = Field(min_length=1)
    summary_format_template: str | None = Field(
        default=None,
        max_length=2000,
        description=(
            "Optional guidance for summary structure, format, and topic focus, "
            "such as Decisions and Next steps. No transcript placeholder is required; "
            "managed system and user prompts remain server-owned."
        ),
    )


class SummarizeResponse(BaseModel):
    """Generated summary."""

    model_config = ConfigDict(frozen=True)

    summary: str
