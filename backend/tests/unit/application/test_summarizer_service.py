"""Unit tests for the summarizer application service."""

import pytest

from ekko.application.services.summarizer_service import SummarizerService
from ekko.core.enums import PIIPolicyErrorCode, Prompt
from ekko.core.exceptions import PIIPolicyViolationError, PromptError
from ekko.core.policies.pii_policy import PIIPolicyError, PIIPolicyOutcome
from ekko.core.value_objects import ResolvedPrompt


class DummyGateway:
    """LLM gateway test double returning a prompt-derived summary."""

    system_prompt = ""

    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
        max_completion_tokens: int,
    ) -> str:
        """Summarize the beginning of the submitted user prompt."""
        _ = (model, temperature, max_completion_tokens)
        self.system_prompt = system_prompt
        return "summary:" + user_prompt[:20]


class DummyPromptPort:
    """Prompt client test double returning configured text."""

    selector = "dummy"

    def __init__(self, text: str = "Summarize:\n{{content}}"):
        """Initialize the test double."""
        self._text = text

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Resolve the configured prompt text, or the name for system prompts."""
        text = self._text if prompt is Prompt.SUMMARY_CHUNKS else prompt.value
        return ResolvedPrompt(prompt=prompt, version="1", text=text)


class FailingPromptPort:
    """Prompt client test double that simulates a missing prompt."""

    selector = "failing"

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Raise a prompt client lookup error."""
        msg = f"{prompt.value} not found"
        raise PromptError(msg)


class PassthroughPIIService:
    """Chunk-preserving PII service test double."""

    def anonymize(self, text: str) -> PIIPolicyOutcome:
        """Preserve the supplied text unchanged."""
        return PIIPolicyOutcome(anonymized_text=text, pii_found=False, match_count=0)


class RedactingPIIService:
    """Replaces every chunk with a fixed redacted marker."""

    def anonymize(self, text: str) -> PIIPolicyOutcome:
        """Replace the supplied text with a marker."""
        _ = text
        return PIIPolicyOutcome(
            anonymized_text="[REDACTED]", pii_found=True, match_count=1
        )


class BlockingPIIService:
    """Fails the PII policy for every chunk (e.g. strict mode, no anonymizer)."""

    def anonymize(self, text: str) -> PIIPolicyOutcome:
        """Produce a blocking PII policy outcome."""
        _ = text
        return PIIPolicyOutcome(
            anonymized_text="",
            pii_found=False,
            match_count=0,
            errors=(
                PIIPolicyError(
                    code=PIIPolicyErrorCode.ANONYMIZER_FAILURE, message="blocked"
                ),
            ),
        )


@pytest.mark.unit
def test_summarizer_returns_summary_with_default_doubles() -> None:
    """Summarize chunks with the default test doubles."""
    svc = SummarizerService(
        gateway=DummyGateway(),
        prompt_client=DummyPromptPort(),
        pii_service=PassthroughPIIService(),
        model="test-model",
    )
    chunks = ["This is a first chunk.", "Second chunk with more details."]
    s = svc.summarize(chunks)
    assert s.startswith("summary:")


@pytest.mark.unit
def test_summarizer_sends_resolved_system_prompt() -> None:
    """The managed summarizer system prompt reaches the gateway."""
    gateway = DummyGateway()
    svc = SummarizerService(
        gateway=gateway,
        prompt_client=DummyPromptPort(),
        pii_service=PassthroughPIIService(),
        model="test-model",
    )

    svc.summarize(["Test chunk"])

    assert gateway.system_prompt == Prompt.SUMMARIZER_SYSTEM.value


@pytest.mark.unit
def test_summarizer_fails_closed_when_prompt_missing() -> None:
    """Missing prompts raise instead of falling back to unversioned text."""
    svc = SummarizerService(
        gateway=DummyGateway(),
        prompt_client=FailingPromptPort(),
        pii_service=PassthroughPIIService(),
        model="test-model",
    )

    with pytest.raises(PromptError):
        svc.summarize(["Test chunk"])


@pytest.mark.unit
def test_summarizer_sends_anonymized_text_to_gateway() -> None:
    """PII service output is sent to the gateway instead of raw text."""
    svc = SummarizerService(
        gateway=DummyGateway(),
        prompt_client=DummyPromptPort(),
        pii_service=RedactingPIIService(),
        model="test-model",
    )

    result = svc.summarize(["Ring mig på 12345678"])

    assert "12345678" not in result
    assert "[REDACT" in result


@pytest.mark.unit
def test_summarizer_raises_on_pii_policy_violation() -> None:
    """Blocking PII policy outcomes raise an application error."""
    svc = SummarizerService(
        gateway=DummyGateway(),
        prompt_client=DummyPromptPort(),
        pii_service=BlockingPIIService(),
        model="test-model",
    )

    with pytest.raises(PIIPolicyViolationError):
        svc.summarize(["Some text"])
