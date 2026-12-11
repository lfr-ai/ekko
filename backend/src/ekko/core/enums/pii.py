"""PII policy enums."""

from __future__ import annotations

from enum import StrEnum, unique


@unique
class PIIEntityType(StrEnum):
    """Categories of personal data the anonymizer detects and redacts.

    Members:
        CPR (str): Danish civil registration (CPR) number.
        EMAIL (str): Email address.
        CREDIT_CARD (str): Payment card number.
        PHONE (str): Danish or international phone number.
        ADDRESS (str): Danish street address with house number.
    """

    CPR = "cpr"
    EMAIL = "email"
    CREDIT_CARD = "credit_card"
    PHONE = "phone"
    ADDRESS = "address"


@unique
class PIIPolicyErrorCode(StrEnum):
    """Machine-readable reasons a PII policy blocked a payload.

    Members:
        ANONYMIZER_FAILURE (str): The anonymizer raised under strict policy.
    """

    ANONYMIZER_FAILURE = "PII_ANONYMIZER_FAILURE"


__all__ = ["PIIEntityType", "PIIPolicyErrorCode"]
