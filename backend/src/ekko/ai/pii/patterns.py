"""Compiled regex patterns for PII detection.

Covers Danish CPR numbers, Danish/international phone numbers,
email addresses, and common address patterns.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Final

from ekko.core.enums import PIIEntityType


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIPattern:
    """A named PII detection pattern."""

    entity_type: PIIEntityType
    pattern: re.Pattern[str]
    replacement: str


# Danish CPR number: DDMMYY-XXXX or DDMMYYXXXX
_CPR_PATTERN = re.compile(
    r"\b(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])(\d{2})[-\s]?(\d{4})\b"
)

# Phone numbers: Danish (+45), international, or local 8-digit, in 3-4 digit groups.
# The 6-digit minimum keeps years and short numbers out; digit boundaries stop
# partial matches inside long digit runs.
_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+\d{1,3}[-.\s]?)?\(?\d{2,4}\)?(?:[-.\s]?\d{2,4}){2,3}(?!\d)"
)

_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

# Street name with a common Danish suffix followed by a house number.
_ADDRESS_PATTERN = re.compile(
    r"\b[A-ZÆØÅ][a-zæøå]+(?:vej|gade|alle|vænge|plads|torv|stræde)\s+\d+\b",
    re.UNICODE,
)

_CREDIT_CARD_PATTERN = re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")


# Ordered most specific first: each pattern redacts before the next one runs.
PII_PATTERNS: Final[tuple[PIIPattern, ...]] = (
    PIIPattern(
        entity_type=PIIEntityType.CPR,
        pattern=_CPR_PATTERN,
        replacement="[CPR-REDACTED]",
    ),
    PIIPattern(
        entity_type=PIIEntityType.EMAIL,
        pattern=_EMAIL_PATTERN,
        replacement="[EMAIL-REDACTED]",
    ),
    PIIPattern(
        entity_type=PIIEntityType.CREDIT_CARD,
        pattern=_CREDIT_CARD_PATTERN,
        replacement="[CARD-REDACTED]",
    ),
    PIIPattern(
        entity_type=PIIEntityType.PHONE,
        pattern=_PHONE_PATTERN,
        replacement="[PHONE-REDACTED]",
    ),
    PIIPattern(
        entity_type=PIIEntityType.ADDRESS,
        pattern=_ADDRESS_PATTERN,
        replacement="[ADDRESS-REDACTED]",
    ),
)
