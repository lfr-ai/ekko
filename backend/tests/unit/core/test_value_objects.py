"""Tests for core value objects."""

from langfuse.model import TemplateParser
import pytest

from ekko.core.enums import PIIEntityType, Prompt
from ekko.core.value_objects import (
    AnonymizedText,
    AudioChunk,
    PIIMatch,
    ResolvedPrompt,
    TranscriptSegment,
)


@pytest.mark.unit
class TestResolvedPrompt:
    """Test resolved prompt compilation."""

    @pytest.mark.parametrize(
        "text",
        [
            "Hi {{name}}.",
            "Hi {{ name }}.",
            "Hi {{name}} and {{other}}.",
            "No variables.",
            "{{{name}}}",
            "{{ name\n}}",
            "{{name}}{{name}}",
        ],
    )
    def test_compile_matches_langfuse(self, text: str) -> None:
        """Compilation should match Langfuse."""
        prompt = ResolvedPrompt(prompt=Prompt.SUMMARY_CHUNKS, version="1", text=text)

        assert prompt.compile(name="Ada") == TemplateParser.compile_template(
            text, {"name": "Ada"}
        )

    def test_compile_keeps_unknown_placeholders(self) -> None:
        """Keep unknown placeholders in compiled output."""
        prompt = ResolvedPrompt(
            prompt=Prompt.SUMMARY_CHUNKS, version="1", text="{{missing}}"
        )

        assert prompt.compile(name="Ada") == "{{missing}}"


class TestAudioChunk:
    """Test audio chunk value object."""

    def test_default_is_empty_stereo_chunk(self) -> None:
        """Default audio chunk is empty stereo."""
        chunk = AudioChunk()
        assert chunk.data == b""
        assert chunk.sample_rate == 48000
        assert chunk.channels == 2

    def test_explicit_data_and_source_are_kept(self) -> None:
        """Explicit data and source are preserved."""
        chunk = AudioChunk(data=b"\x00\x01", source="microphone")
        assert len(chunk.data) == 2
        assert chunk.source == "microphone"


class TestTranscriptSegment:
    """Test transcript segment value object."""

    def test_default_is_empty_zero_confidence(self) -> None:
        """Default segment is empty with zero confidence."""
        seg = TranscriptSegment()
        assert seg.text == ""
        assert seg.confidence == 0.0

    def test_timing_yields_duration(self) -> None:
        """Calculate segment duration from timing."""
        seg = TranscriptSegment(
            text="hello", start_seconds=1.0, end_seconds=2.5, confidence=0.95
        )
        assert seg.end_seconds - seg.start_seconds == 1.5


class TestPIIMatch:
    """Test PII match value object."""

    def test_fields_are_preserved(self) -> None:
        """PII match fields are preserved."""
        match = PIIMatch(
            entity_type=PIIEntityType.EMAIL, start=0, end=5, text="x@y.z", score=1.0
        )
        assert match.entity_type is PIIEntityType.EMAIL


class TestAnonymizedText:
    """Test anonymized text value object."""

    def test_clean_text_has_no_pii(self) -> None:
        """Clean text should report no PII."""
        result = AnonymizedText(original_text="hello", anonymized_text="hello")
        assert not result.has_pii

    def test_matches_mark_text_as_pii(self) -> None:
        """PII matches mark text as containing PII."""
        match = PIIMatch(
            entity_type=PIIEntityType.EMAIL, start=0, end=10, text="a@b.com", score=1.0
        )
        result = AnonymizedText(
            original_text="a@b.com test",
            anonymized_text="[REDACTED] test",
            pii_matches=(match,),
        )
        assert result.has_pii
        assert len(result.pii_matches) == 1
