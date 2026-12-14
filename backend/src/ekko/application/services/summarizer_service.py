"""Summarizer orchestration service with format template support."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from typing import TYPE_CHECKING, Protocol, final

from ekko.core.enums import Prompt
from ekko.core.types import MaxTokens, ModelDeploymentName, Temperature

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ekko.core.policies.pii_policy import PIIPolicyOutcome
    from ekko.core.ports import ChatPort, PromptPort


_logger = logging.getLogger(__name__)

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
    """Orchestrate one final summary through managed prompts and PII policy."""

    gateway: ChatPort
    prompt_client: PromptPort
    pii_service: _PIITextPolicy
    model: ModelDeploymentName

    def summarize(
        self,
        chunks: Iterable[str],
        format_template: str | None = None,
    ) -> str:
        r"""Summarize text chunks and optionally apply format template.

        Pipeline:
        1. Anonymize all chunks via PII policy
        2. If format_template provided: anonymize template, include in user message
        3. Call LLM to generate summary (following template guidance if provided)
        4. Produce one final summary of the complete conversation

        The LLM is responsible for following the format template instructions.
        Both transcript and template are PII-sanitized before the AI boundary.

        Args:
            chunks (Iterable[str]): Raw text chunks to summarize.
            format_template (str | None): Optional plain-text format instructions
                (e.g., "## Decisions\n{{content}}\n## Next steps"). The LLM will
                follow these instructions when formatting the summary.

        Returns:
            str: Final formatted summary.

        Raises:
            PIIPolicyViolationError: If PII policy rejects a chunk or template.
            PromptError: If a prompt cannot be resolved.
        """
        materialized_chunks = tuple(chunks)
        safe_chunks = tuple(self._anonymize(chunk) for chunk in materialized_chunks)

        system_prompt = self.prompt_client.resolve(Prompt.SUMMARIZER_SYSTEM)
        prompt = self.prompt_client.resolve(Prompt.SUMMARY_CHUNKS)

        transcript_text = "\n\n".join(safe_chunks)
        content = json.dumps(
            {
                "transcript": transcript_text,
                "summary_format": (
                    self._anonymize(format_template) if format_template else None
                ),
            },
            ensure_ascii=False,
        )

        final_summary = self.gateway.chat(
            system_prompt=system_prompt.compile(),
            user_prompt=prompt.compile(content=content),
            model=self.model,
            temperature=_SUMMARIZER_TEMPERATURE,
            max_completion_tokens=_SUMMARIZER_MAX_TOKENS,
        )

        _logger.info(
            "Summarization completed",
            extra={
                "chunk_count": len(materialized_chunks),
                "summary_length": len(final_summary),
                "prompt_version": prompt.version,
                "system_prompt_version": system_prompt.version,
                "has_format_template": format_template is not None,
            },
        )

        return final_summary

    def _anonymize(self, chunk: str) -> str:
        """Apply the PII policy to one chunk, failing closed on policy errors."""
        outcome = self.pii_service.anonymize(chunk)
        outcome.raise_for_errors()
        return outcome.anonymized_text
