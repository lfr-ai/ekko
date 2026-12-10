"""AI-related enums."""

from __future__ import annotations

from enum import StrEnum, auto, unique


@unique
class Prompt(StrEnum):
    """Prompt template identifiers for AI pipeline stages.

    Members:
        SUMMARY_CHUNKS (str): Chunked transcript summarization prompt.
        SUMMARIZER_SYSTEM (str): System prompt for the summarizer.
        CONVERSATIONAL_SYSTEM (str): Conversational assistant system prompt.
    """

    SUMMARY_CHUNKS = auto()
    SUMMARIZER_SYSTEM = auto()
    CONVERSATIONAL_SYSTEM = auto()


__all__ = ["Prompt"]
