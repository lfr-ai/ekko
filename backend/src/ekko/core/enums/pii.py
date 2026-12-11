"""PII policy enums."""

from __future__ import annotations

from enum import StrEnum, unique


@unique
class PIIPolicyErrorCode(StrEnum):
    """Machine-readable reasons a PII policy blocked a payload.

    Members:
        ANONYMIZER_FAILURE (str): The anonymizer raised under strict policy.
    """

    ANONYMIZER_FAILURE = "PII_ANONYMIZER_FAILURE"


__all__ = ["PIIPolicyErrorCode"]
