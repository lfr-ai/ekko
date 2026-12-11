"""PII detection and anonymization value objects."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ekko.core.enums import PIIEntityType


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIMatch:
    """A detected PII occurrence."""

    entity_type: PIIEntityType
    start: int
    end: int
    text: str
    score: float


@dataclass(frozen=True, kw_only=True, slots=True)
class AnonymizedText:
    """Result of PII anonymization."""

    original_text: str = ""
    anonymized_text: str = ""
    pii_matches: tuple[PIIMatch, ...] = ()

    @property
    def has_pii(self) -> bool:
        """Whether any PII was detected."""
        return len(self.pii_matches) > 0
