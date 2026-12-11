"""Tests for provider-neutral chat routing, errors, and telemetry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override
from unittest.mock import MagicMock, patch

import litellm
import litellm.types.utils
from pydantic import SecretStr
import pytest

from ekko.config.enums import ChatProvider
from ekko.config.settings.chat import ChatSettings
from ekko.core.exceptions import LLMError
from ekko.core.ports.external.metrics_port import MetricsPort
from ekko.infrastructure.clients.chat_client import ChatClient
from ekko.infrastructure.clients.chat_router import ChatRouter


@dataclass(kw_only=True, slots=True)
class _MetricsRecorder(MetricsPort):
    """Record metrics for testing."""

    successes: list[tuple[str, float]] = field(default_factory=list)
    failures: list[tuple[str, float]] = field(default_factory=list)
    token_usage: list[tuple[str, int, int]] = field(default_factory=list)
    costs: list[tuple[str, float]] = field(default_factory=list)

    @override
    def record_request_success(
        self, *, operation: str, duration_seconds: float
    ) -> None:
        """Record successful request."""
        self.successes.append((operation, duration_seconds))

    @override
    def record_request_failure(
        self, *, operation: str, duration_seconds: float
    ) -> None:
        """Record failed request."""
        self.failures.append((operation, duration_seconds))

    @override
    def record_token_usage(
        self,
        *,
        operation: str,
        input_tokens: int,
        output_tokens: int,
    ) -> None:
        """Record token usage."""
        self.token_usage.append((operation, input_tokens, output_tokens))

    @override
    def record_cost(self, *, operation: str, cost_usd: float) -> None:
        """Record operation cost."""
        self.costs.append((operation, cost_usd))


def _response(
    content: str, *, usage: litellm.types.utils.Usage | None = None
) -> litellm.ModelResponse:
    """Create a mock LLM response."""
    return litellm.ModelResponse(
        choices=[{"message": {"role": "assistant", "content": content}}],
        usage=usage,
    )


@pytest.mark.unit
def test_chat_rejects_unexpected_provider_result() -> None:
    """Reject unexpected provider response type."""
    client = ChatClient(settings=ChatSettings())

    with (
        patch(
            "ekko.infrastructure.clients.chat_client.litellm.completion",
            return_value=object(),
        ),
        pytest.raises(LLMError, match="non-streaming request"),
    ):
        client.chat(system_prompt="system", user_prompt="user", model="gpt-4o-mini")


class TestRouterFallbackBehavior:
    """Test chat router fallback behavior."""

    @pytest.mark.unit
    def test_configured_fallbacks_create_ordered_model_mapping(self) -> None:
        """Create ordered model mapping with configured fallbacks."""
        settings = ChatSettings(
            default_deployment="gpt-4o-mini",
            fallback_deployments=["gpt-4o"],
            openai_api_key=SecretStr("openai-key"),
        )

        with patch(
            "ekko.infrastructure.clients.chat_router.litellm.Router"
        ) as router_factory:
            router_factory.return_value = MagicMock()

            router = ChatRouter.from_config(settings)

        assert router is not None
        router_kwargs = router_factory.call_args.kwargs
        assert router_kwargs["fallbacks"] == [{"openai/gpt-4o-mini": ["openai/gpt-4o"]}]
        assert router_kwargs["model_list"][0]["litellm_params"]["api_key"] == (
            "openai-key"
        )

    @pytest.mark.unit
    def test_default_model_uses_router_and_non_default_uses_direct_client(
        self,
    ) -> None:
        """Default model routes through router, non-default through direct client."""
        settings = ChatSettings(default_deployment="gpt-4o-mini")
        router_client = MagicMock()
        router_client.completion.return_value = _response("routed")
        router = MagicMock(spec=ChatRouter)
        router.router = router_client
        router.should_route.side_effect = lambda model_name: (
            model_name == "openai/gpt-4o-mini"
        )
        client = ChatClient(settings=settings, router=router)

        with patch(
            "ekko.infrastructure.clients.chat_client.litellm.completion",
            return_value=_response("direct"),
        ) as direct_completion:
            routed = client.chat(
                system_prompt="system",
                user_prompt="user",
                model="gpt-4o-mini",
            )
            direct = client.chat(
                system_prompt="system",
                user_prompt="user",
                model="openai/gpt-4o",
            )

        assert routed == "routed"
        assert direct == "direct"
        router_client.completion.assert_called_once()
        direct_completion.assert_called_once()


class TestRetryExceptionHandling:
    """Test exception handling and retries."""

    @pytest.mark.unit
    def test_transient_error_retries_before_translation(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify transient error retries before translation."""
        monkeypatch.setattr("tenacity.nap.time.sleep", lambda _seconds: None)
        settings = ChatSettings()
        client = ChatClient(settings=settings)
        failure = litellm.APIError(
            message="provider unavailable",
            status_code=503,
            model="gpt-4o-mini",
            llm_provider="openai",
        )

        with patch(
            "ekko.infrastructure.clients.chat_client.litellm.completion",
            side_effect=[failure, failure, _response("recovered")],
        ) as completion:
            result = client.chat(
                system_prompt="system",
                user_prompt="user",
                model="gpt-4o-mini",
            )

        assert result == "recovered"
        assert completion.call_count == 3

    @pytest.mark.unit
    def test_exhausted_transient_error_raises_core_error_after_retries(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify exhausted transient error raises core error after retries."""
        monkeypatch.setattr("tenacity.nap.time.sleep", lambda _seconds: None)
        settings = ChatSettings()
        client = ChatClient(settings=settings)
        failure = litellm.APIError(
            message="provider unavailable",
            status_code=503,
            model="gpt-4o-mini",
            llm_provider="openai",
        )

        with (
            patch(
                "ekko.infrastructure.clients.chat_client.litellm.completion",
                side_effect=failure,
            ) as completion,
            pytest.raises(LLMError, match="provider request failed"),
        ):
            client.chat(
                system_prompt="system",
                user_prompt="user",
                model="gpt-4o-mini",
            )

        assert completion.call_count == 3


class TestProviderCredentialResolution:
    """Tests for provider-specific model and credential resolution."""

    @pytest.mark.unit
    def test_anthropic_provider_prefixes_unqualified_model(self) -> None:
        """Verify anthropic provider prefixes unqualified model."""
        settings = ChatSettings(
            provider=ChatProvider.ANTHROPIC,
            litellm_api_key=SecretStr("anthropic-key"),
        )

        with patch(
            "ekko.infrastructure.clients.chat_client.litellm.completion",
            return_value=_response("response"),
        ) as completion:
            ChatClient(settings=settings).chat(
                system_prompt="system",
                user_prompt="user",
                model="claude-3-opus",
            )

        call_kwargs = completion.call_args.kwargs
        assert call_kwargs["model"] == "anthropic/claude-3-opus"
        assert call_kwargs["api_key"] == "anthropic-key"

    @pytest.mark.unit
    def test_prefixed_provider_uses_generic_credentials(self) -> None:
        """Verify prefixed provider uses generic credentials."""
        settings = ChatSettings(
            provider=ChatProvider.OPENAI,
            openai_api_key=SecretStr("openai-key"),
            litellm_api_key=SecretStr("anthropic-key"),
            litellm_api_base="https://example.com/anthropic",
        )
        response = _response("response")

        with patch(
            "ekko.infrastructure.clients.chat_client.litellm.completion",
            return_value=response,
        ) as completion:
            ChatClient(settings=settings).chat(
                system_prompt="system",
                user_prompt="user",
                model="anthropic/claude-3-opus",
            )

        call_kwargs = completion.call_args.kwargs
        assert call_kwargs["api_key"] == "anthropic-key"
        assert call_kwargs["api_base"] == "https://example.com/anthropic"

    @pytest.mark.unit
    def test_azure_prefix_uses_azure_credentials(self) -> None:
        """Verify azure prefix uses azure credentials."""
        settings = ChatSettings(
            provider=ChatProvider.OPENAI,
            openai_api_key=SecretStr("openai-key"),
            azure_openai_endpoint="https://test.openai.azure.com/",
            azure_openai_key=SecretStr("azure-key"),
            azure_openai_version="2025-02-01-preview",
        )

        with patch(
            "ekko.infrastructure.clients.chat_client.litellm.completion",
            return_value=_response("response"),
        ) as completion:
            ChatClient(settings=settings).chat(
                system_prompt="system",
                user_prompt="user",
                model="azure/deployment",
            )

        call_kwargs = completion.call_args.kwargs
        assert call_kwargs["api_base"] == "https://test.openai.azure.com/"
        assert call_kwargs["api_key"] == "azure-key"


class TestMetricsPortIntegration:
    """Tests for chat-client usage and cost metrics recording."""

    @pytest.mark.unit
    def test_successful_request_records_usage_and_cost(self) -> None:
        """Verify successful request records token usage and cost."""
        response = _response(
            "response",
            usage=litellm.types.utils.Usage(
                prompt_tokens=5,
                completion_tokens=3,
                total_tokens=8,
            ),
        )
        metrics = _MetricsRecorder()

        with (
            patch(
                "ekko.infrastructure.clients.chat_client.litellm.completion",
                return_value=response,
            ),
            patch(
                "ekko.infrastructure.clients.chat_client.litellm.completion_cost",
                return_value=0.02,
            ),
        ):
            ChatClient(settings=ChatSettings(), metrics_port=metrics).chat(
                system_prompt="system",
                user_prompt="user",
                model="gpt-4o-mini",
            )

        assert len(metrics.successes) == 1
        assert metrics.token_usage == [("chat", 5, 3)]
        assert metrics.costs == [("chat", 0.02)]

    @pytest.mark.unit
    def test_unpriced_model_records_usage_without_failing(self) -> None:
        """Verify an unpriced deployment still succeeds and records tokens only."""
        response = _response(
            "response",
            usage=litellm.types.utils.Usage(
                prompt_tokens=5,
                completion_tokens=3,
                total_tokens=8,
            ),
        )
        metrics = _MetricsRecorder()

        with (
            patch(
                "ekko.infrastructure.clients.chat_client.litellm.completion",
                return_value=response,
            ),
            patch(
                "ekko.infrastructure.clients.chat_client.litellm.completion_cost",
                side_effect=Exception("model not mapped"),
            ),
        ):
            result = ChatClient(settings=ChatSettings(), metrics_port=metrics).chat(
                system_prompt="system",
                user_prompt="user",
                model="custom-deployment",
            )

        assert result == "response"
        assert len(metrics.successes) == 1
        assert metrics.token_usage == [("chat", 5, 3)]
        assert metrics.costs == []

    @pytest.mark.unit
    def test_failed_request_records_failure_without_content(self) -> None:
        """Verify failed request records failure without content."""
        metrics = _MetricsRecorder()
        failure = litellm.APIError(
            message="provider unavailable",
            status_code=503,
            model="gpt-4o-mini",
            llm_provider="openai",
        )

        with (
            patch("tenacity.nap.time.sleep", lambda _seconds: None),
            patch(
                "ekko.infrastructure.clients.chat_client.litellm.completion",
                side_effect=failure,
            ),
            pytest.raises(LLMError, match="provider request failed"),
        ):
            ChatClient(settings=ChatSettings(), metrics_port=metrics).chat(
                system_prompt="not recorded",
                user_prompt="not recorded",
                model="gpt-4o-mini",
            )

        assert len(metrics.failures) == 1
        assert metrics.token_usage == []
        assert metrics.costs == []
