"""Tests for core value objects."""

from langfuse.model import TemplateParser
import pytest

from ekko.core.enums import Prompt
from ekko.core.value_objects import (
    AnonymizedText,
    AudioChunk,
    ConversationSummary,
    IntentClassification,
    PIIMatch,
    ResolvedPrompt,
    TranscriptSegment,
)


@pytest.mark.unit
class TestResolvedPrompt:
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
        prompt = ResolvedPrompt(prompt=Prompt.SUMMARY_CHUNKS, version="1", text=text)

        assert prompt.compile(name="Ada") == TemplateParser.compile_template(
            text, {"name": "Ada"}
        )

    def test_compile_keeps_unknown_placeholders(self) -> None:
        prompt = ResolvedPrompt(
            prompt=Prompt.SUMMARY_CHUNKS, version="1", text="{{missing}}"
        )

        assert prompt.compile(name="Ada") == "{{missing}}"


class TestAudioChunk:
    def test_default_is_empty_stereo_chunk(self) -> None:
        chunk = AudioChunk()
        assert chunk.data == b""
        assert chunk.sample_rate == 48000
        assert chunk.channels == 2

    def test_explicit_data_and_source_are_kept(self) -> None:
        chunk = AudioChunk(data=b"\x00\x01", source="microphone")
        assert len(chunk.data) == 2
        assert chunk.source == "microphone"


class TestTranscriptSegment:
    def test_default_is_empty_zero_confidence(self) -> None:
        seg = TranscriptSegment()
        assert seg.text == ""
        assert seg.confidence == 0.0

    def test_timing_yields_duration(self) -> None:
        seg = TranscriptSegment(
            text="hello", start_seconds=1.0, end_seconds=2.5, confidence=0.95
        )
        assert seg.end_seconds - seg.start_seconds == 1.5


class TestPIIMatch:
    def test_fields_are_preserved(self) -> None:
        match = PIIMatch(entity_type="email", start=0, end=5, text="x@y.z", score=1.0)
        assert match.entity_type == "email"


class TestAnonymizedText:
    def test_clean_text_has_no_pii(self) -> None:
        result = AnonymizedText(original_text="hello", anonymized_text="hello")
        assert not result.has_pii

    def test_matches_mark_text_as_pii(self) -> None:
        match = PIIMatch(
            entity_type="email", start=0, end=10, text="a@b.com", score=1.0
        )
        result = AnonymizedText(
            original_text="a@b.com test",
            anonymized_text="[REDACTED] test",
            pii_matches=(match,),
        )
        assert result.has_pii
        assert len(result.pii_matches) == 1


class TestConversationSummary:
    def test_default_is_neutral_without_topics(self) -> None:
        summary = ConversationSummary()
        assert summary.sentiment == "neutral"
        assert summary.key_topics == ()

    def test_explicit_fields_are_kept(self) -> None:
        summary = ConversationSummary(
            text="Discussion about pensions",
            key_topics=("pensions", "retirement"),
            action_items=("Follow up on plan details",),
        )
        assert len(summary.key_topics) == 2


class TestIntentClassification:
    def test_default_is_unknown_zero_confidence(self) -> None:
        intent = IntentClassification()
        assert intent.intent == "unknown"
        assert intent.confidence == 0.0

    def test_explicit_entities_are_kept(self) -> None:
        intent = IntentClassification(
            intent="question", confidence=0.95, entities={"topic": "pension"}
        )
        assert intent.entities["topic"] == "pension"
