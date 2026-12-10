"""Summarizer orchestration service."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Protocol, final

from ekko.core.enums import Prompt
from ekko.core.exceptions import PIIPolicyViolationError, PromptError
from ekko.core.types import MaxTokens, ModelDeploymentName, Temperature
from ekko.core.value_objects import ResolvedPrompt

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ekko.core.policies.pii_policy import PIIPolicyOutcome
    from ekko.core.ports import ChatPort, PromptPort


_logger = logging.getLogger(__name__)
_FALLBACK_SUMMARY_PROMPT = ResolvedPrompt(
    prompt=Prompt.SUMMARY_CHUNKS,
    version="fallback",
    text="Summarize the following content concisely:\n{{content}}",
)
_SUMMARIZER_SYSTEM_PROMPT = "Summarizer"

_SUMMARIZER_MAX_TOKENS = MaxTokens(512)
_SUMMARIZER_TEMPERATURE = Temperature(0.0)


class _PIITextPolicy(Protocol):
    """Structural dependency: anonymize one text payload per the PII policy."""

    def anonymize(self, text: str) -> PIIPolicyOutcome:
        """Apply the configured PII policy to *text*."""
        ...


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SummarizerService:
    """Orchestrates multi-chunk summarization via the prompt client."""

    gateway: ChatPort
    prompt_client: PromptPort
    pii_service: _PIITextPolicy
    model: ModelDeploymentName

    def summarize(self, chunks: Iterable[str]) -> str:
        """Summarize text chunks into one summary of their anonymized content.

        Every chunk is passed through the PII policy first; raw text never
        reaches the ChatPort gateway. Keeps orchestration at application
        level (PII enforcement, chunking, prompt assembly).
        """
        materialized_chunks = tuple(chunks)
        safe_chunks = tuple(self._anonymize(chunk) for chunk in materialized_chunks)

        system_prompt = _SUMMARIZER_SYSTEM_PROMPT
        try:
            prompt = self.prompt_client.resolve(Prompt.SUMMARY_CHUNKS)
        except PromptError as exc:
            _logger.warning(
                "Summary prompt unavailable; using fallback",
                extra={"prompt_key": Prompt.SUMMARY_CHUNKS, "error": str(exc)},
            )
            prompt = _FALLBACK_SUMMARY_PROMPT

        user_prompt = prompt.compile(content="\n\n".join(safe_chunks))

        summary = self.gateway.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=self.model,
            temperature=_SUMMARIZER_TEMPERATURE,
            max_completion_tokens=_SUMMARIZER_MAX_TOKENS,
        )
        _logger.info(
            "Summarization completed",
            extra={
                "chunk_count": len(materialized_chunks),
                "summary_length": len(summary),
                "prompt_version": prompt.version,
            },
        )
        return summary

    def _anonymize(self, chunk: str) -> str:
        """Apply the PII policy to one chunk, failing closed on policy errors."""
        outcome = self.pii_service.anonymize(chunk)
        if outcome.errors:
            message = "; ".join(error.message for error in outcome.errors)
            raise PIIPolicyViolationError(message)
        return outcome.anonymized_text
