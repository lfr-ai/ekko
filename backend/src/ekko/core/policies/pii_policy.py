"""Domain policy for PII handling on inbound text payloads.

Encodes the strict/standard decision rules for anonymizing user-provided
text before it reaches downstream AI or persistence. Framework-independent:
the anonymizer is consumed through its core port so this module has no
dependency on the AI or infrastructure verticals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ekko.core.enums import PIIPolicyErrorCode
from ekko.core.exceptions import PIIPolicyViolationError

if TYPE_CHECKING:
    from ekko.core.ports.external.pii_anonymizer_port import PIIAnonymizerPort


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIPolicyError:
    """PII policy error contract surfaced to callers."""

    code: PIIPolicyErrorCode
    message: str


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIPolicyOutcome:
    """Result of applying PII policy to a text payload."""

    anonymized_text: str
    pii_found: bool
    match_count: int
    errors: tuple[PIIPolicyError, ...] = ()

    def raise_for_errors(self) -> None:
        """Fail closed when the policy blocked the payload.

        Raises:
            PIIPolicyViolationError: If the outcome carries any policy errors.
        """
        if self.errors:
            raise PIIPolicyViolationError(
                "; ".join(error.message for error in self.errors)
            )


def apply_pii_policy(
    *, text: str, anonymizer: PIIAnonymizerPort, strict: bool
) -> PIIPolicyOutcome:
    """Apply strict/standard PII policy to one user-provided text payload.

    Args:
        text (str): Raw user-provided text.
        anonymizer (PIIAnonymizerPort): Anonymizer used to redact PII.
        strict (bool): Fail closed when the anonymizer fails; otherwise pass
            the text through unchanged.

    Returns:
        PIIPolicyOutcome: Anonymized text, match statistics, and policy errors.
    """
    try:
        result = anonymizer.anonymize(text)
    except Exception:  # noqa: BLE001 - anonymizer failure must fail closed under strict policy
        if not strict:
            return PIIPolicyOutcome(
                anonymized_text=text, pii_found=False, match_count=0
            )
        return PIIPolicyOutcome(
            anonymized_text="",
            pii_found=False,
            match_count=0,
            errors=(
                PIIPolicyError(
                    code=PIIPolicyErrorCode.ANONYMIZER_FAILURE,
                    message="PII anonymizer failed while strict policy is enabled.",
                ),
            ),
        )

    return PIIPolicyOutcome(
        anonymized_text=result.anonymized_text,
        pii_found=result.has_pii,
        match_count=len(result.pii_matches),
    )
