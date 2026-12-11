"""PII anonymizer — scrubs sensitive data before sending to LLM services."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from ekko.ai.pii.patterns import PII_PATTERNS, PIIPattern
from ekko.core.value_objects import AnonymizedText, PIIMatch

if TYPE_CHECKING:
    from ekko.core.enums import PIIEntityType

_logger = logging.getLogger(__name__)

# Regex detections are deterministic, so every match carries full confidence.
_REGEX_MATCH_SCORE = 1.0


class PIIAnonymizer:
    """Regex-based PII anonymizer.

    Usage::

        anonymizer = PIIAnonymizer()
        result = anonymizer.anonymize("Ring mig på 12345678")
        assert "[PHONE-REDACTED]" in result.anonymized_text
    """

    def __init__(
        self,
        patterns: tuple[PIIPattern, ...] = PII_PATTERNS,
        *,
        enabled_types: frozenset[PIIEntityType] | None = None,
    ):
        """Select the PII patterns this anonymizer applies.

        Args:
            patterns (tuple[PIIPattern, ...]): Candidate detection patterns.
            enabled_types (frozenset[PIIEntityType] | None): Entity types to keep; ``None`` keeps all.
        """
        if enabled_types is not None:
            self._patterns = tuple(
                p for p in patterns if p.entity_type in enabled_types
            )
        else:
            self._patterns = patterns

    def anonymize(self, text: str) -> AnonymizedText:
        """Detect and replace PII in the given text."""
        matches: list[PIIMatch] = []
        anonymized = text

        for pattern in self._patterns:
            for match in pattern.pattern.finditer(text):
                is_already_redacted = any(
                    match.start() < m.end and m.start < match.end() for m in matches
                )
                if is_already_redacted:
                    continue
                matches.append(
                    PIIMatch(
                        entity_type=pattern.entity_type,
                        start=match.start(),
                        end=match.end(),
                        text=match.group(),
                        score=_REGEX_MATCH_SCORE,
                    )
                )

            anonymized = pattern.pattern.sub(pattern.replacement, anonymized)

        if matches:
            _logger.debug("PII anonymized", extra={"match_count": len(matches)})

        return AnonymizedText(
            original_text=text,
            anonymized_text=anonymized,
            pii_matches=tuple(matches),
        )

    def contains_pii(self, text: str) -> bool:
        """Quick check whether text contains any PII."""
        return any(p.pattern.search(text) for p in self._patterns)
