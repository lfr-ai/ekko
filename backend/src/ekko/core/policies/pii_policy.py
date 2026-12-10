"""Domain policy for PII handling on inbound text payloads.

Encodes the strict/standard decision rules for anonymizing user-provided
text before it reaches downstream AI or persistence. Framework-independent:
the anonymizer is consumed through its core port so this module has no
dependency on the AI or infrastructure verticals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ekko.core.ports.external.pii_anonymizer_port import PIIAnonymizerPort

_PII_POLICY_PROFILE_STRICT = "strict"
_PII_POLICY_ANONYMIZER_FAILURE_CODE = "PII_ANONYMIZER_FAILURE"


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIPolicyError:
    """PII policy error contract surfaced to callers."""

    code: str
    message: str


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIPolicyOutcome:
    """Result of applying PII policy to a text payload."""

    anonymized_text: str
    pii_found: bool
    match_count: int
    errors: tuple[PIIPolicyError, ...] = ()


@dataclass(frozen=True, kw_only=True, slots=True)
class PIIPolicyConfig:
    """Minimal PII policy configuration for a single operation."""

    profile: str

    @property
    def strict(self) -> bool:
        """Whether strict fail-closed policy should be applied."""
        return self.profile.strip().lower() == _PII_POLICY_PROFILE_STRICT


def apply_pii_policy(
    *, text: str, anonymizer: PIIAnonymizerPort, settings: PIIPolicyConfig
) -> PIIPolicyOutcome:
    """Apply strict/standard PII policy to one user-provided text payload."""
    try:
        result = anonymizer.anonymize(text)
    except Exception:  # noqa: BLE001  # anonymizer failure must fail closed under strict policy
        if not settings.strict:
            return PIIPolicyOutcome(
                anonymized_text=text, pii_found=False, match_count=0
            )
        return PIIPolicyOutcome(
            anonymized_text="",
            pii_found=False,
            match_count=0,
            errors=(
                PIIPolicyError(
                    code=_PII_POLICY_ANONYMIZER_FAILURE_CODE,
                    message="PII anonymizer failed while strict policy is enabled.",
                ),
            ),
        )

    return PIIPolicyOutcome(
        anonymized_text=result.anonymized_text,
        pii_found=result.has_pii,
        match_count=len(result.pii_matches),
    )
