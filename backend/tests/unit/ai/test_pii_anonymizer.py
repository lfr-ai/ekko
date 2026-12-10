"""Tests for PII anonymizer."""

import pytest

from ekko.ai.pii.anonymizer import PIIAnonymizer
from ekko.ai.pii.patterns import PII_PATTERNS


class TestPIIAnonymizer:
    def test_detects_danish_cpr(self) -> None:
        anonymizer = PIIAnonymizer()
        result = anonymizer.anonymize("Mit CPR er 010190-1234")
        assert result.has_pii
        assert "[CPR-REDACTED]" in result.anonymized_text
        assert any(m.entity_type == "cpr" for m in result.pii_matches)

    def test_email_is_redacted(self) -> None:
        anonymizer = PIIAnonymizer()
        result = anonymizer.anonymize("Send til test@example.com")
        assert result.has_pii
        assert "[EMAIL-REDACTED]" in result.anonymized_text

    def test_phone_number_is_redacted(self) -> None:
        anonymizer = PIIAnonymizer()
        result = anonymizer.anonymize("Ring på +45 12 34 56 78")
        assert result.has_pii
        assert "[PHONE-REDACTED]" in result.anonymized_text

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("Ring på +45 12 34 56 78.", "Ring på [PHONE-REDACTED]."),
            ("Ring på 12 34 56 78.", "Ring på [PHONE-REDACTED]."),
            ("Kort 4111 1111 1111 1111.", "Kort [CARD-REDACTED]."),
            ("Mødet er i 2026.", "Mødet er i 2026."),
        ],
    )
    def test_anonymize_when_grouped_digits_then_redacts_whole_value(
        self, text: str, expected: str
    ) -> None:
        result = PIIAnonymizer().anonymize(text)

        assert result.anonymized_text == expected

    def test_anonymize_when_patterns_overlap_then_counts_value_once(self) -> None:
        result = PIIAnonymizer().anonymize("CPR 010190-1234")

        assert [match.entity_type for match in result.pii_matches] == ["cpr"]

    def test_no_pii_in_clean_text(self) -> None:
        anonymizer = PIIAnonymizer()
        text = "Hej, hvordan har du det?"
        result = anonymizer.anonymize(text)
        assert not result.has_pii
        assert result.anonymized_text == text

    def test_preserves_non_pii_content(self) -> None:
        anonymizer = PIIAnonymizer()
        result = anonymizer.anonymize("Kontakt os på test@example.com for mere info")
        assert "Kontakt os på" in result.anonymized_text
        assert "for mere info" in result.anonymized_text

    def test_enabled_types_filter(self) -> None:
        anonymizer = PIIAnonymizer(enabled_types=frozenset({"email"}))
        result = anonymizer.anonymize("CPR: 010190-1234, email: test@example.com")
        # Only email should be redacted
        assert "[EMAIL-REDACTED]" in result.anonymized_text
        # CPR should remain (since only email is enabled)
        assert "010190" in result.anonymized_text

    def test_contains_pii_quick_check(self) -> None:
        anonymizer = PIIAnonymizer()
        assert anonymizer.contains_pii("test@example.com")
        assert not anonymizer.contains_pii("Hello world")

    def test_multiple_pii_in_same_text(self) -> None:
        anonymizer = PIIAnonymizer()
        text = "CPR: 010190-1234, email: test@example.com"
        result = anonymizer.anonymize(text)
        assert len(result.pii_matches) >= 2

    def test_anonymize_twice_when_long_digit_run_then_is_idempotent(self) -> None:
        anonymizer = PIIAnonymizer()
        text = "00000000000000000000000000000"

        first_pass = anonymizer.anonymize(text)
        second_pass = anonymizer.anonymize(first_pass.anonymized_text)

        assert second_pass.anonymized_text == first_pass.anonymized_text

    def test_patterns_are_compiled(self) -> None:
        for pattern in PII_PATTERNS:
            assert pattern.name
            assert pattern.pattern
            assert pattern.replacement
