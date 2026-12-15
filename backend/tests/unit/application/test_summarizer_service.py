"""Managed-prompt and fail-closed PII summarization boundaries."""

import json

import pytest

from ekko.application.services.summarizer_service import SummarizerService
from ekko.core.enums import Prompt
from ekko.core.exceptions import PIIPolicyViolationError, PromptError
from ekko.core.policies.pii_policy import PIIPolicyError, PIIPolicyOutcome
from ekko.core.value_objects import ResolvedPrompt

pytestmark = pytest.mark.unit


class CapturingGateway:
    """Capture the single provider request."""

    system_prompt = ""
    user_prompt = ""
    calls = 0

    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        temperature: float,
        max_completion_tokens: int,
    ) -> str:
        """Keep prompt data inspectable without calling a provider."""
        _ = (model, temperature, max_completion_tokens)
        self.system_prompt = system_prompt
        self.user_prompt = user_prompt
        self.calls += 1
        return "Final summary."


class ManagedPrompts:
    """Resolve both managed prompt roles."""

    selector = "fixture"

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Preserve a recognizable managed user-message prefix."""
        return ResolvedPrompt(
            prompt=prompt,
            version="fixture-v2",
            text=(
                "Managed:\n{{content}}"
                if prompt is Prompt.SUMMARY_CHUNKS
                else "Managed system rules"
            ),
        )


class RedactingPolicy:
    """Sanitize both transcript and format guidance."""

    def anonymize(self, text: str) -> PIIPolicyOutcome:
        """Replace fixture PII before it crosses the chat boundary."""
        return PIIPolicyOutcome(
            anonymized_text=text.replace("private@example.com", "[EMAIL-REDACTED]"),
            pii_found="private@example.com" in text,
            match_count=text.count("private@example.com"),
        )


@pytest.mark.parametrize("template", [None, "## Decisions\n## Actions"])
def test_complete_transcript_uses_both_managed_prompts(template: str | None) -> None:
    """Templates never bypass managed compilation or trigger per-chunk summaries."""
    gateway = CapturingGateway()
    service = SummarizerService(
        gateway=gateway,
        prompt_client=ManagedPrompts(),
        pii_service=RedactingPolicy(),
        model="fixture",
    )
    assert service.summarize(["First.", "Last."], template) == "Final summary."
    assert gateway.calls == 1
    assert gateway.system_prompt == "Managed system rules"
    assert gateway.user_prompt.startswith("Managed:\n")
    assert json.loads(gateway.user_prompt.removeprefix("Managed:\n")) == {
        "transcript": "First.\n\nLast.",
        "summary_format": template,
    }


def test_transcript_and_template_are_anonymized() -> None:
    """No raw PII appears in either field of the compiled user message."""
    gateway = CapturingGateway()
    service = SummarizerService(
        gateway=gateway,
        prompt_client=ManagedPrompts(),
        pii_service=RedactingPolicy(),
        model="fixture",
    )
    service.summarize(
        ["Contact private@example.com."], "For private@example.com: ## Actions"
    )
    assert "private@example.com" not in gateway.user_prompt
    assert gateway.user_prompt.count("[EMAIL-REDACTED]") == 2


def test_policy_failure_does_not_call_provider() -> None:
    """A rejected template is not forwarded to the model."""

    class BlockingPolicy:
        def anonymize(self, text: str) -> PIIPolicyOutcome:
            _ = text
            return PIIPolicyOutcome(
                anonymized_text="",
                pii_found=False,
                match_count=0,
                errors=(PIIPolicyError(message="blocked"),),
            )

    gateway = CapturingGateway()
    service = SummarizerService(
        gateway=gateway,
        prompt_client=ManagedPrompts(),
        pii_service=BlockingPolicy(),
        model="fixture",
    )
    with pytest.raises(PIIPolicyViolationError):
        service.summarize(["Private text"])
    assert gateway.calls == 0


def test_missing_prompt_fails_closed() -> None:
    """A managed-prompt failure cannot fall back to hard-coded instructions."""

    class MissingPrompts:
        selector = "missing"

        def resolve(self, prompt: Prompt) -> ResolvedPrompt:
            msg = f"Missing {prompt.value}"
            raise PromptError(msg)

    gateway = CapturingGateway()
    service = SummarizerService(
        gateway=gateway,
        prompt_client=MissingPrompts(),
        pii_service=RedactingPolicy(),
        model="fixture",
    )
    with pytest.raises(PromptError, match="Missing"):
        service.summarize(["Text"], "## Actions")
    assert gateway.calls == 0
