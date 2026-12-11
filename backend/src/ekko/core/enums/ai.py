"""AI-related enums."""

from __future__ import annotations

from enum import StrEnum, auto, unique


@unique
class Prompt(StrEnum):
    """Prompt template identifiers for AI pipeline stages.

    Members:
        SUMMARY_CHUNKS (str): Chunked transcript summarization prompt.
        SUMMARIZER_SYSTEM (str): System prompt for the summarizer.
    """

    SUMMARY_CHUNKS = auto()
    SUMMARIZER_SYSTEM = auto()


@unique
class LLMOperation(StrEnum):
    """LLM operation names recorded as OpenTelemetry ``gen_ai.operation.name``.

    Members:
        CHAT (str): Chat completion request.
    """

    CHAT = auto()


__all__ = ["LLMOperation", "Prompt"]
